# PDF Report Generator

FlyRank Internship — Backend Track — Week 4/7 — Assignment A8/BE-08

A small pipeline that turns rows in a SQLite database into a real PDF sales
report, generated and served by a FastAPI endpoint: **query → render → store
→ serve**.

## What this is

- **Dataset:** Option A — "the little shop." `report.db` has one `orders`
  table (`id`, `customer`, `product`, `amount`, `created_at`), seeded with
  ~200 random orders.
- **Lane:** Python — FastAPI + built-in `sqlite3` + a headless HTML-to-PDF
  renderer.
- **Rendering tool note:** the assignment spec calls for **Playwright**
  (headless Chromium). This project was built inside a sandboxed dev
  environment with no network access to Playwright's browser-binary CDN, so
  `playwright install chromium` cannot download a browser here. **WeasyPrint**
  is used instead — a real, pip-installable HTML/CSS-to-PDF renderer, no
  browser download required. It's a drop-in swap: only `render_pdf()` in
  `render.py` changes. A commented-out Playwright version of that function is
  included in `render.py` for use on a machine with full internet access.

## How to run

```bash
pip install -r requirements.txt

# 1. Seed the database (safe to run twice — always re-seeds to 200 rows)
python3 seed.py

# 2. Start the API
python3 -m uvicorn main:app --port 8000

# 3. In another terminal: generate a report
curl -i -X POST http://localhost:8000/reports

# 4. Download it
curl -o my-report.pdf http://localhost:8000/reports/1/file
```

## Endpoints

| Method | Path                    | Behavior                                                  |
|--------|-------------------------|-------------------------------------------------------------|
| GET    | `/health`               | `{"status": "ok"}`                                          |
| POST   | `/reports`               | Runs the full pipeline, returns `201` + `id` + file link. Same-day repeat calls return the existing report with `200` instead of generating again. Pass `{"force": true}` to force a fresh one. |
| GET    | `/reports/{id}`         | The report row (path, created_at, file link). `404` if unknown. |
| GET    | `/reports/{id}/file`    | Streams the PDF from disk. `404` if unknown or missing on disk. |

## The aggregation SQL (Stage 2)

```sql
-- total orders
SELECT COUNT(*) AS n FROM orders;

-- total revenue
SELECT SUM(amount) AS total FROM orders;

-- top 5 products by revenue
SELECT product, SUM(amount) AS revenue, COUNT(*) AS orders
FROM orders
GROUP BY product
ORDER BY revenue DESC
LIMIT 5;

-- orders per day, last 7 days
SELECT created_at AS day, COUNT(*) AS orders, SUM(amount) AS revenue
FROM orders
WHERE created_at >= date('now', '-7 day')
GROUP BY created_at
ORDER BY created_at ASC;
```

## POST → download proof

```
$ curl -i -X POST http://localhost:8000/reports
HTTP/1.1 201 Created
content-type: application/json

{"id":1,"path":"/.../reports/1.pdf","created_at":"2026-08-25T01:59:33Z","file":"/reports/1/file"}

$ curl -o my-report.pdf http://localhost:8000/reports/1/file
$ file my-report.pdf
my-report.pdf: PDF document, version 1.7
```

The POST takes a few visible seconds — rendering ~200 rows across 7 pages of
PDF is real work, not instant.

## Stage 4 sentence — when would this move out of the request?

Once a single report generation regularly takes more than ~1–2 seconds, or
once more than a handful of users can trigger it concurrently, I'd move
generation into a background job (the A7 pattern): `POST /reports` would
return `202` + an id immediately, a worker would run query → render → save as
separate steps, and the client would poll `GET /reports/{id}` for a
`pending` → `done` status instead of holding the HTTP connection open.

## Stage 5 — idempotency

**What the check protects against:** a user double-clicking "Generate
report" (or a flaky client retrying a POST that actually succeeded) turning
one intended report into two, wasting render time and leaving duplicate
files on disk with no way to tell which one is "the" report for that day.

**Real-world example:** an e-commerce checkout button without this kind of
guard can charge a customer's card twice for the same order — "click twice,
pay twice" is the same failure mode as the workshop's "never email a
customer twice," just with real money attached instead of an inbox.

**Proof — two rapid POSTs, one file:**

```
$ curl -o /dev/null -s -w "%{http_code}\n" -X POST http://localhost:8000/reports
200
$ curl -o /dev/null -s -w "%{http_code}\n" -X POST http://localhost:8000/reports
200
$ ls reports/
1.pdf   <- only one file for today, both responses carried id: 1

$ curl -X POST -H "Content-Type: application/json" -d '{"force": true}' http://localhost:8000/reports
{"id": 2, ...}   <- force:true makes a genuinely new one
```

## Sample report — page 1

![Report page 1](docs/report-page1.png)

## Project layout

```
main.py        FastAPI app: /health, POST /reports, GET /reports/:id, GET /reports/:id/file
db.py          SQLite connection + schema (orders, reports)
seed.py        Seeds ~200 random orders, safe to run twice
reporting.py   The four aggregation queries -> one report dict
render.py      HTML template + PDF rendering (WeasyPrint; Playwright variant in comments)
requirements.txt
docs/          README assets (screenshot)
```

`reports/` (generated PDFs) and `report.db` are gitignored — the seed script
and code are the recipe; the generated files are disposable.
