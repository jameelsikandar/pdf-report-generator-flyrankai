from datetime import date, datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse

from db import get_conn, init_db
from render import REPORTS_DIR, build_html, render_pdf
from reporting import get_report_data

app = FastAPI(title="PDF Report Generator")
init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


def _report_to_dict(row) -> dict:
    return {
        "id": row["id"],
        "path": row["path"],
        "created_at": row["created_at"],
        "file": f"/reports/{row['id']}/file",
    }


@app.post("/reports", status_code=201)
def create_report(body: dict | None = None, response: Response = None):
    force = bool((body or {}).get("force", False))
    today = date.today().isoformat()

    conn = get_conn()

    # Idempotency: same request twice on the same day -> one effect, one file.
    # A double-clicked "generate" button must not produce two PDFs.
    if not force:
        existing = conn.execute(
            "SELECT * FROM reports WHERE date(created_at) = ? ORDER BY id DESC LIMIT 1",
            (today,),
        ).fetchone()
        if existing:
            conn.close()
            response.status_code = 200
            return _report_to_dict(existing)

    # --- the pipeline: query -> render -> store ---
    report_data = get_report_data()
    orders = [dict(r) for r in conn.execute(
        "SELECT * FROM orders ORDER BY created_at DESC"
    ).fetchall()]
    html = build_html(report_data, orders)

    cur = conn.execute(
        "INSERT INTO reports (path, created_at) VALUES (?, ?)",
        ("", datetime.now(timezone.utc).isoformat()),
    )
    report_id = cur.lastrowid

    out_path = REPORTS_DIR / f"{report_id}.pdf"
    render_pdf(html, out_path)

    conn.execute(
        "UPDATE reports SET path = ? WHERE id = ?",
        (str(out_path), report_id),
    )
    conn.commit()

    row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()

    return _report_to_dict(row)


@app.get("/reports/{report_id}")
def get_report(report_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="report not found")
    return _report_to_dict(row)


@app.get("/reports/{report_id}/file")
def get_report_file(report_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="report not found")
    path = Path(row["path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="file missing on disk")
    return FileResponse(path, media_type="application/pdf", filename=path.name)
