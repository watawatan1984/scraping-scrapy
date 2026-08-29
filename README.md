# scraping-scrapy

## これはボイラープレートです

`scraping-scrapy` は Scrapy で商品一覧のような反復データを取得し、CSV に保存するための boilerplate です。完成済みのサービスではなく、`config/example.yaml` を編集して対象サイト、抽出フィールド、停止条件、安全設定を差し替える前提です。

このリポジトリのデモは `ProductItem` という名前を使いますが、実体は `dict[str, str]` ベースの柔軟な行データです。`title`、`price`、`href` はサンプル用で、実行時の CSV 列は YAML の `extract.fields` と `output.field_order` で決まります。

## 30分で動かす

Windows PowerShell で、リポジトリ直下から `.venv` を使います。

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev,playwright]"
.\.venv\Scripts\python -m http.server 8767 --bind 127.0.0.1 --directory tests\fixtures\demo_site
```

`python --version` が Python 3.11 以上であることを確認してください。

別の PowerShell で設定検証と実クロールを実行します。

```powershell
.\.venv\Scripts\python -m scraper --config config\example.yaml --dry-run
.\.venv\Scripts\python -m scraper --config config\example.yaml
```

venvをactivate済みの場合や他OSでは、共有CLI形式として次のコマンドでも実行できます。

```powershell
python -m scraper --config config/example.yaml
```

期待される証拠は、標準出力の `2 rows written to output\items.csv` 相当の表示と、BOM 付き `utf-8-sig` の CSV です。

```csv
title,price,href
Item 1,"1,000 JPY",http://127.0.0.1:8767/catalog/detail-1.html
Item 2,"2,000 JPY",http://127.0.0.1:8767/catalog/detail-2.html
```

テストのローカル HTTP サーバーも同じ 8767 番ポートを使うため、手動サーバーを起動したまま `pytest` を走らせる場合は先に止めてください。

## YAMLの編集箇所

主に編集するのは `config/example.yaml` です。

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

`headers` と `cookies` は値を直接書かず、`env:VARIABLE_NAME` 形式だけを受け付けます。例: `Authorization: env:SCRAPER_AUTHORIZATION`。`.env`、cookie ファイル、ブラウザ profile、token、secret、credential を含むファイルは追跡対象にしない運用です。

## SpiderとCrawlSpider

`crawler.spider: http` は `DemoHttpSpider` を使い、一覧ページ上の `extract.row_selector` から直接行を抜きます。`crawler.pagination.next_css` があれば、`limits.max_pages` と `limits.max_items` の範囲内で次ページを辿ります。

`crawler.spider: crawl` は Scrapy の `CrawlSpider` と `Rule` のデモです。現在の実装は `/catalog/page-N.html` を一覧ページ、`/catalog/detail-N.html` を詳細ページとして扱い、詳細ページだけから item を作ります。実サイトに合わせる場合は `src/scraper/spiders/crawl_spider.py` の `LinkExtractor` と `parse_detail` の対象を調整してください。

## Item・Item Loader・Pipeline

`ProductItem` は固定スキーマのデータクラスではなく、CSV 出力列に合わせてキーを持てる `dict[str, str]` です。`ProductLoader` は空白を正規化し、`RequiredFieldsPipeline` は `required: true` の欠落検知と `output.dedupe_keys` による重複除外を行います。

商品以外の求人、記事、物件、店舗などに使う場合も、まず YAML の `fields` と列名を変えれば動きます。型やバリデーションを強くしたい場合だけ、item と pipeline を対象ドメインに合わせて拡張します。

## CSS/XPathとデータ整形

各 field は `css` または `xpath` のどちらかを持ちます。`::text` はテキスト、`::attr(href)` や `attr: href` は属性値です。`kind: url`、`href`、`src` を示す selector はレスポンス URL を基準に絶対 URL へ変換されます。

複数値が必要な場合は `multiple: true` と `join_with` を使います。必須列は `required: true`、取れない時の代替値は `default` で指定します。まずブラウザの開発者ツールや Scrapy shell で selector を確認し、次に YAML へ移すと失敗が切り分けやすくなります。

## ページネーションと停止条件

`limits.max_pages` は受信して処理するページ数の上限、`limits.max_items` は CSV に流す item 数の上限です。HTTP spider は `crawler.pagination.next_css` で次ページリンクを取得します。CrawlSpider は `Rule` 側でリンクを発見するため、サンプルの `next_css` は主に HTTP spider 用です。

終了条件は意図的に小さく始めてください。初回は `max_pages: 1`、`max_items: 5` 程度で構造を確認し、CSV とログが期待通りになってから増やします。

## robots.txt・AutoThrottle・Retry

既定では `ROBOTSTXT_OBEY` は `true`、`AUTOTHROTTLE_ENABLED` は `true`、`COOKIES_ENABLED` は `false` です。`AUTOTHROTTLE_START_DELAY` は `request.delay_seconds` から設定され、`DOWNLOAD_DELAY` も同じ値を使います。

Retry は有効で、`request.max_retries`、`crawler.retry_backoff_seconds`、`RETRY_HTTP_CODES` `500, 502, 503, 504, 522, 524, 408, 429` を使います。この boilerplate は Scrapy 標準の RetryMiddleware を差し替え、指数バックオフを入れた `RetryBackoffMiddleware` を使います。

## 動的ページとscrapy-playwright

動的ページでも、まず HTTP レスポンス、埋め込み JSON、公開 API、ソースデータの replay で取れるかを確認します。ブラウザ自動操作は遅く、壊れやすく、ログイン・CAPTCHA・WAF・利用規約の問題を増やすため最初の選択肢ではありません。

必要な場合だけ `crawler.spider: dynamic` とし、optional extra の `scrapy-playwright` を使います。`dynamic` を選ぶと `DOWNLOAD_HANDLERS` に `scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler`、`TWISTED_REACTOR` に `twisted.internet.asyncioreactor.AsyncioSelectorReactor`、`PLAYWRIGHT_BROWSER_TYPE` に `chromium` が設定されます。

```powershell
.\.venv\Scripts\python -m pip install -e ".[playwright]"
.\.venv\Scripts\python -m playwright install chromium
```

この bridge は downloader handler を有効にし、request に `meta["playwright"] = True` を付ける最小実装です。認証、CAPTCHA、robots.txt、rate limit、アクセス制御を回避する目的では使いません。

## ログ・Screenshot・CSVでのデバッグ

ログは `logging.level` と `logging.format` で変更できます。通常は `INFO`、selector 調査やリクエスト URL の確認時だけ `DEBUG` にします。標準エラーには Retry、終了理由、DEBUG 時の取得 URL が出るため、CSV の行数と合わせて確認してください。

CSV は `output.path` に出力され、既定で `utf-8-sig` です。Excel で日本語を開く前提ならこのままにします。差分確認やプログラム処理が中心なら `utf-8` へ変えても構いません。Screenshot は標準機能では保存しません。必要な場合は scrapy-playwright の page hook などで明示的に追加してください。

## 実サイトを低頻度で確認する例

`src/scraper/yahoo_finance_history.py` は、Yahoo!ファイナンスの時系列ページから指定3銘柄の直近取引日、終値、出来高を取得し、ローカルCSVへ重複なく追記する実践例です。

```powershell
.\.venv\Scripts\python -m scraper.yahoo_finance_history
```

既定の取得対象は `7203.T`、`6501.T`、`9104.T`、出力先は `.artifacts/yahoo-finance-history.csv` です。`stock_code + trade_date` を重複キーにするため、同じ取引日のデータを再実行しても行は増えません。土日祝日を含むため、「昨日」は暦日ではなく時系列表の直近取引日として扱います。

この例は `ROBOTSTXT_OBEY=true`、同時リクエスト数1、リクエスト間隔2秒、Cookie無効で動作します。Yahoo!ファイナンスの注意事項では株式情報の転用が禁じられているため、生成CSVは `.gitignore` 対象のローカル検証用です。実値CSVを公開・販売・再配布しないでください。

対象を変更するときは、利用規約、robots.txt、再配布可否、アクセス頻度を改めて確認してください。HTML見出しが変わった場合は、推測した列で保存せず明示的に停止します。

## スリープと待機

固定 `sleep` は本番の待機戦略ではありません。通常は AutoThrottle、`DOWNLOAD_DELAY`、Retry backoff、HTTP の状態コードを使います。固定待機を使ってよいのは、ローカルデモの制御、障害再現、対象サイトに負荷をかけないための一時的な調査、または外部の明示ルールに従う controlled pacing だけです。

## 安全上の非目標

この boilerplate はアクセス制御の回避、ログイン状態の盗用、CAPTCHA 回避、WAF 回避、非公開 API の探索、個人情報の大量収集、規約違反の自動化を目的にしません。cookie、token、secret、credential は Git に入れず、必要な値は環境変数から渡します。

公開サイトで実行する前に、robots.txt、利用規約、負荷、取得対象の個人情報性、再配布可否を確認してください。家族やチームで共有する場合は、対象 URL、目的、取得項目、頻度、停止条件、保存先を明文化してから実行します。

## トラブルシューティング

`connection refused` が出る場合は、8767 番のローカルサーバーが起動しているか確認します。`configuration error` は YAML の型、必須項目、`env:` 参照、`output.path` の安全制約を見直します。`crawl produced zero rows` は `row_selector` と各 field selector が対象 HTML と合っていない状態です。

CSV が文字化けする場合は `encoding: utf-8-sig` のまま Excel で開きます。Retry が多い場合は対象サイトの負荷、robots.txt、rate limit、User-Agent、`delay_seconds` を見直します。動的ページで空になる場合は、ブラウザ表示ではなく HTML ソースやネットワークタブの JSON に目的データがあるかを先に確認します。

## 関連するscraping-xxxリポジトリ

このリポジトリは Scrapy 版です。関連する `scraping-xxx` リポジトリを使う場合も、共通方針は同じです。HTTP で取れるデータを優先し、設定ファイルに対象と抽出ルールを閉じ込め、出力・ログ・テストで証拠を残し、secret や cookie をリポジトリへ入れません。

- [Selenium版](https://github.com/watawatan1984/scraping-selenium)
- [Playwright版](https://github.com/watawatan1984/scraping-playwright)
- [Scrapy版](https://github.com/watawatan1984/scraping-scrapy)
- [Scrapling版](https://github.com/watawatan1984/scraping-scrapling)
