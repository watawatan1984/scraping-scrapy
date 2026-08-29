# scraping-scrapy

## This is a boilerplate

`scraping-scrapy` is a Scrapy boilerplate for extracting repeated rows such as product listings and exporting them to CSV. It is not a finished scraping service. You are expected to edit `config/example.yaml` for the target URLs, extraction fields, stop limits, and safety settings.

The demo uses the name `ProductItem`, but the runtime contract is intentionally flexible: it is a `dict[str, str]` row. `title`, `price`, and `href` are sample columns, while the actual CSV columns come from `extract.fields` and `output.field_order`.

## Run it in 30 minutes

From the repository root, use the repo `.venv` in Windows PowerShell.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev,playwright]"
.\.venv\Scripts\python -m http.server 8767 --bind 127.0.0.1 --directory tests\fixtures\demo_site
```

Confirm that `python --version` reports Python 3.11 or newer.

In another PowerShell window, validate the config and run the real crawl.

```powershell
.\.venv\Scripts\python -m scraper --config config\example.yaml --dry-run
.\.venv\Scripts\python -m scraper --config config\example.yaml
```

If the venv is already activated, or on another OS, use this shared CLI form:

```powershell
python -m scraper --config config/example.yaml
```

Expected evidence is a stdout line equivalent to `2 rows written to output\items.csv` and a BOM-prefixed `utf-8-sig` CSV.

```csv
title,price,href
Item 1,"1,000 JPY",http://127.0.0.1:8767/catalog/detail-1.html
Item 2,"2,000 JPY",http://127.0.0.1:8767/catalog/detail-2.html
```

The integration tests also use local port 8767. Stop the manual server before running `pytest`.

## YAML keys to edit

Most changes belong in `config/example.yaml`.

```yaml
start_urls:
  - http://127.0.0.1:8767/catalog/page-1.html
request:
  timeout_seconds: 15.0
  delay_seconds: 0.25
  max_retries: 3
  headers: {}
  cookies: {}
limits:
  max_pages: 2
  max_items: 50
extract:
  row_selector: ".card"
  fields:
    - name: title
      css: "h2::text"
    - name: price
      css: ".price::text"
    - name: href
      css: "a::attr(href)"
      kind: url
output:
  path: output/items.csv
  encoding: utf-8-sig
  include_header: true
  field_order: [title, price, href]
  dedupe_keys: [href]
  allow_empty: false
crawler:
  spider: http
  obey_robots_txt: true
  auto_throttle: true
  cookies_enabled: false
  retry_backoff_seconds: 0.5
  user_agent: "scraping-scrapy-boilerplate/0.1 (+local-demo)"
  pagination:
    next_css: "a.next::attr(href)"
logging:
  level: INFO
  format: "%(asctime)s %(levelname)s %(name)s %(message)s"
```

`headers` and `cookies` must use `env:VARIABLE_NAME` references instead of literal values. Example: `Authorization: env:SCRAPER_AUTHORIZATION`. `.env` files, cookie files, browser profiles, tokens, secrets, and credential files are intentionally excluded from source control.

## Spider and CrawlSpider

`crawler.spider: http` uses `DemoHttpSpider`, which extracts rows directly from `extract.row_selector` on listing pages. When `crawler.pagination.next_css` is set, it follows the next-page link while staying under `limits.max_pages` and `limits.max_items`.

`crawler.spider: crawl` uses Scrapy `CrawlSpider` and `Rule` objects. The current demo treats `/catalog/page-N.html` as listing pages and `/catalog/detail-N.html` as detail pages, and only emits items from detail pages. For a real site, adjust the `LinkExtractor` rules and `parse_detail` target in `src/scraper/spiders/crawl_spider.py`.

## Item, Item Loader, and Pipeline

`ProductItem` is not a fixed schema data class. It is a `dict[str, str]` that can carry the CSV fields configured at runtime. `ProductLoader` normalizes whitespace, and `RequiredFieldsPipeline` enforces fields marked with `required: true` and deduplicates rows using `output.dedupe_keys`.

For jobs, articles, real estate, stores, or other row-shaped data, start by changing YAML field names and selectors. Add stricter item or pipeline behavior only when the target domain needs stronger validation.

## CSS/XPath and data shaping

Each field uses either `css` or `xpath`. `::text` extracts text, while `::attr(href)` or `attr: href` extracts attributes. Selectors that target URLs, including `kind: url`, `href`, and `src`, are resolved against the response URL.

Use `multiple: true` and `join_with` for multi-value fields. Use `required: true` for required columns and `default` for fallback values. Check selectors in browser dev tools or Scrapy shell before moving them into YAML.

## Pagination and stop conditions

`limits.max_pages` caps processed pages, and `limits.max_items` caps emitted CSV rows. The HTTP spider uses `crawler.pagination.next_css` for next-page links. The CrawlSpider discovers links through rules, so the sample `next_css` mainly applies to the HTTP spider.

Start small. Use values such as `max_pages: 1` and `max_items: 5`, confirm the CSV and logs, then raise the limits.

## robots.txt, AutoThrottle, and Retry

By default, `ROBOTSTXT_OBEY` is `true`, `AUTOTHROTTLE_ENABLED` is `true`, and `COOKIES_ENABLED` is `false`. `AUTOTHROTTLE_START_DELAY` comes from `request.delay_seconds`, and `DOWNLOAD_DELAY` uses the same value.

Retry is enabled and uses `request.max_retries`, `crawler.retry_backoff_seconds`, and `RETRY_HTTP_CODES` `500, 502, 503, 504, 522, 524, 408, 429`. This boilerplate disables Scrapy's default retry middleware and installs `RetryBackoffMiddleware` for exponential backoff.

## Dynamic pages and scrapy-playwright

For dynamic pages, first check whether the data can be replayed from HTTP responses, embedded JSON, public APIs, or other source data. Browser automation is slower, less stable, and more likely to collide with login, CAPTCHA, WAF, and terms-of-service boundaries.

Use `crawler.spider: dynamic` only when the optional `scrapy-playwright` bridge is needed. When `dynamic` is selected, the settings include `DOWNLOAD_HANDLERS` with `scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler`, `TWISTED_REACTOR` with `twisted.internet.asyncioreactor.AsyncioSelectorReactor`, and `PLAYWRIGHT_BROWSER_TYPE` with `chromium`.

```powershell
.\.venv\Scripts\python -m pip install -e ".[playwright]"
.\.venv\Scripts\python -m playwright install chromium
```

The bridge enables the downloader handler and sets `meta["playwright"] = True` on requests. It is not for bypassing authentication, CAPTCHA, robots.txt, rate limits, or access controls.

## Debugging with logs, screenshots, and CSV

Set `logging.level` and `logging.format` in YAML. Use `INFO` normally and `DEBUG` only while investigating selectors, crawl flow, or per-request URLs. Scrapy logs retry behavior, finish reasons, and request URLs at DEBUG on stderr; compare those with CSV row counts.

CSV output goes to `output.path` and defaults to `utf-8-sig`. Keep that encoding when opening Japanese data in Excel. Switch to `utf-8` when downstream tooling prefers it. Screenshots are not saved by default. Add them explicitly through scrapy-playwright page hooks when needed.

## Sleep and waits

Fixed `sleep` calls are not the production waiting strategy. Prefer AutoThrottle, `DOWNLOAD_DELAY`, retry backoff, and HTTP status handling. Fixed waits are acceptable only for local demos, reproducing a failure, temporary investigation that avoids load spikes, or controlled pacing required by an external rule.

## Safety non-goals

This boilerplate is not for bypassing access controls, stealing login state, solving CAPTCHA, evading WAFs, probing private APIs, mass-harvesting personal data, or automating against terms of service. Cookies, tokens, secrets, and credentials must stay out of Git and should be passed through environment variables when needed.

Before running against a public site, check robots.txt, terms of service, load, personal-data implications, and redistribution rights. When sharing with family or a team, write down the target URL, purpose, fields, frequency, stop conditions, and storage location before running it.

## Troubleshooting

`connection refused` usually means the local server is not running on port 8767. `configuration error` points to YAML shape, required fields, `env:` references, or the protected `output.path` rules. `crawl produced zero rows` means `row_selector` or field selectors do not match the target HTML.

If CSV text is garbled, keep `encoding: utf-8-sig` when opening it in Excel. If retries spike, review site load, robots.txt, rate limits, User-Agent, and `delay_seconds`. If a dynamic page is empty, inspect the HTML source and network JSON before using browser automation.

## Related scraping-xxx repositories

This is the Scrapy version. The related `scraping-xxx` repositories should follow the same operating contract: prefer HTTP-accessible source data, keep target and extraction rules in config, preserve output/log/test evidence, and never commit secrets or cookies.

- [Selenium version](https://github.com/watawatan1984/scraping-selenium)
- [Playwright version](https://github.com/watawatan1984/scraping-playwright)
- [Scrapy version](https://github.com/watawatan1984/scraping-scrapy)
- [Scrapling version](https://github.com/watawatan1984/scraping-scrapling)
