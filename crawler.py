import argparse
import json
import time
from collections import deque
from typing import Iterable, List, Set
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def normalize_url(url: str) -> str:
    parsed = urlparse(url)
    cleaned = parsed._replace(fragment="")
    return cleaned.geturl()


def iter_links(soup: BeautifulSoup, allowed_domain: str) -> Iterable[str]:
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if href.startswith("javascript:"):
            continue
        absolute = urljoin(allowed_domain, href)
        parsed = urlparse(absolute)
        if parsed.scheme not in {"http", "https"}:
            continue
        if not parsed.netloc.endswith(urlparse(allowed_domain).netloc):
            continue
        yield normalize_url(absolute)


def extract_course_links(soup: BeautifulSoup, allowed_domain: str) -> List[str]:
    return [link for link in iter_links(soup, allowed_domain) if "/course/" in urlparse(link).path]


def extract_listing_links(soup: BeautifulSoup, allowed_domain: str) -> List[str]:
    return [
        link
        for link in iter_links(soup, allowed_domain)
        if "/course/" not in urlparse(link).path
    ]


def fetch(session: requests.Session, url: str) -> str:
    response = session.get(url, timeout=20)
    response.raise_for_status()
    return response.text


def parse_course_details(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    title = None
    description = None

    title_meta = soup.find("meta", property="og:title")
    if title_meta and title_meta.get("content"):
        title = title_meta["content"].strip()

    description_meta = soup.find("meta", attrs={"name": "description"})
    if description_meta and description_meta.get("content"):
        description = description_meta["content"].strip()

    page_title = soup.find("title")
    if not title and page_title and page_title.text:
        title = page_title.text.strip()

    return {"url": url, "title": title, "description": description}


def crawl_courses(
    start_url: str,
    max_pages: int = 5,
    max_courses: int = 20,
    delay_seconds: float = 1.0,
) -> dict:
    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)

    visited_pages: Set[str] = set()
    visited_courses: Set[str] = set()
    courses = []

    queue: deque[str] = deque([normalize_url(start_url)])

    while queue and len(visited_pages) < max_pages and len(courses) < max_courses:
        current_url = queue.popleft()
        if current_url in visited_pages:
            continue
        visited_pages.add(current_url)

        try:
            html = fetch(session, current_url)
        except requests.RequestException as exc:
            print(f"Failed to fetch {current_url}: {exc}")
            continue

        soup = BeautifulSoup(html, "html.parser")
        for course_link in extract_course_links(soup, current_url):
            if course_link in visited_courses or len(courses) >= max_courses:
                continue
            try:
                course_html = fetch(session, course_link)
            except requests.RequestException as exc:
                print(f"Failed to fetch course {course_link}: {exc}")
                continue
            course_details = parse_course_details(course_html, course_link)
            courses.append(course_details)
            visited_courses.add(course_link)
            time.sleep(delay_seconds)

        for listing_link in extract_listing_links(soup, current_url):
            if listing_link not in visited_pages and len(visited_pages) + len(queue) < max_pages:
                queue.append(listing_link)

        time.sleep(delay_seconds)

    return {"start_url": start_url, "pages_visited": len(visited_pages), "courses": courses}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crawl Udemy pages to collect course introductions.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("start_url", help="Udemy URL to start crawling from")
    parser.add_argument("--max-pages", type=int, default=5, help="Maximum non-course pages to fetch")
    parser.add_argument("--max-courses", type=int, default=20, help="Maximum number of course detail pages to fetch")
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay in seconds between HTTP requests to avoid overwhelming the site",
    )
    parser.add_argument(
        "--output",
        default="courses.json",
        help="Path to write the collected course data as JSON",
    )

    args = parser.parse_args()
    results = crawl_courses(
        start_url=args.start_url,
        max_pages=args.max_pages,
        max_courses=args.max_courses,
        delay_seconds=args.delay,
    )

    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2)
    print(f"Saved {len(results['courses'])} courses to {args.output}")


if __name__ == "__main__":
    main()
