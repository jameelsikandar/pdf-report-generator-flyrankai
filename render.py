"""Builds an HTML report from report data, then prints it to a PDF file.

NOTE on tooling: the assignment spec calls for Playwright (a headless
Chromium browser) to do the HTML -> PDF "print" step. This sandbox has no
network access to Playwright's browser-binary CDN, so `playwright install
chromium` cannot download a browser here. WeasyPrint is used instead — it is
also a real, professional HTML/CSS-to-PDF renderer (pip-installable, no
browser download required), and it is a drop-in replacement: only this
function changes. A commented-out Playwright version is included below so
swapping back on a machine with full internet access is a one-line change.
"""

from datetime import date
from pathlib import Path

from weasyprint import HTML

REPORTS_DIR = Path(__file__).parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


def build_html(report: dict, all_orders: list[dict]) -> str:
    today = date.today().isoformat()

    top_rows = "".join(
        f"<tr><td>{p['product']}</td><td>{p['orders']}</td>"
        f"<td>${p['revenue']:.2f}</td></tr>"
        for p in report["top_products"]
    )

    order_rows = "".join(
        f"<tr><td>{o['id']}</td><td>{o['customer']}</td><td>{o['product']}</td>"
        f"<td>${o['amount']:.2f}</td><td>{o['created_at']}</td></tr>"
        for o in all_orders
    )

    return f"""
    <html>
    <head>
    <style>
        @page {{ size: A4; margin: 2cm; }}
        body {{ font-family: Helvetica, Arial, sans-serif; color: #1a1a1a; }}
        h1 {{ font-size: 22px; margin-bottom: 0; }}
        .subtitle {{ color: #666; margin-top: 4px; }}
        .totals {{ display: flex; gap: 40px; margin: 20px 0; }}
        .totals div {{ font-size: 14px; }}
        .totals strong {{ display: block; font-size: 20px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
        th, td {{ text-align: left; padding: 6px 8px; border-bottom: 1px solid #ddd; font-size: 11px; }}
        th {{ background: #f2f2f2; }}
        thead {{ display: table-header-group; }}
        tr {{ break-inside: avoid; page-break-inside: avoid; }}
        h2 {{ font-size: 15px; margin-top: 30px; border-bottom: 2px solid #333; padding-bottom: 4px; }}
    </style>
    </head>
    <body>
        <h1>Sales Report</h1>
        <p class="subtitle">Generated on {today}</p>

        <div class="totals">
            <div>Total orders<strong>{report['total_orders']}</strong></div>
            <div>Total revenue<strong>${report['total_revenue']:.2f}</strong></div>
        </div>

        <h2>Top 5 products by revenue</h2>
        <table>
            <thead><tr><th>Product</th><th>Orders</th><th>Revenue</th></tr></thead>
            <tbody>{top_rows}</tbody>
        </table>

        <h2>All orders ({len(all_orders)})</h2>
        <table>
            <thead><tr><th>ID</th><th>Customer</th><th>Product</th><th>Amount</th><th>Date</th></tr></thead>
            <tbody>{order_rows}</tbody>
        </table>
    </body>
    </html>
    """


def render_pdf(html: str, out_path: Path) -> None:
    HTML(string=html).write_pdf(str(out_path))


# --- Playwright equivalent (kept for reference / real-machine use) ---
#
# from playwright.sync_api import sync_playwright
#
# def render_pdf_playwright(html: str, out_path: Path) -> None:
#     with sync_playwright() as p:
#         browser = p.chromium.launch()
#         page = browser.new_page()
#         page.set_content(html)
#         page.pdf(path=str(out_path), format="A4", print_background=True)
#         browser.close()


if __name__ == "__main__":
    from db import get_conn
    from reporting import get_report_data

    conn = get_conn()
    orders = [dict(r) for r in conn.execute(
        "SELECT * FROM orders ORDER BY created_at DESC"
    ).fetchall()]
    conn.close()

    report = get_report_data()
    html = build_html(report, orders)
    out = REPORTS_DIR / "test.pdf"
    render_pdf(html, out)
    print(f"Wrote {out}")
