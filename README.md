# Crawl

Python script that fetches Udemy pages and collects course introductions.

## Setup

Install dependencies with:

```bash
pip install -r requirements.txt
```

## Usage

Run the crawler by providing a Udemy URL to start from (for example the homepage):

```bash
python crawler.py "https://www.udemy.com/"
```

You can control the crawl using the available flags:

- `--max-pages`: maximum number of non-course listing pages to visit.
- `--max-courses`: maximum number of course detail pages to fetch.
- `--delay`: delay in seconds between HTTP requests to avoid overwhelming the site.
- `--output`: path to write the collected JSON output.

Example that starts from your provided URL, crawls up to 3 listing pages and 10 courses, and saves the results to `udemy_courses.json`:

```bash
python crawler.py "https://www.udemy.com/?casx=ks&im_ref=1vsy96QoyxycU%3A1X33xQyzJnUkpWMn3tMzUlUk0&sharedid=1868737&irpid=313262&utm_medium=affiliate&utm_source=impact&utm_audience=mx&utm_tactic=%22EU%22%2C%22Subnetwork%22&utm_content=3281534&utm_campaign=313262&irgwc=1&afsrc=1&gad_source=1" \
  --max-pages 3 \
  --max-courses 10 \
  --delay 1.0 \
  --output udemy_courses.json
```

The script writes a JSON file containing each course URL, title, and description.
