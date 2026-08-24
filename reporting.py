"""Turns rows in report.db into the small set of numbers a report needs."""

from db import get_conn


def get_report_data() -> dict:
    conn = get_conn()

    total_orders = conn.execute(
        "SELECT COUNT(*) AS n FROM orders"
    ).fetchone()["n"]

    total_revenue = conn.execute(
        "SELECT SUM(amount) AS total FROM orders"
    ).fetchone()["total"] or 0.0

    top_products = conn.execute(
        """
        SELECT product, SUM(amount) AS revenue, COUNT(*) AS orders
        FROM orders
        GROUP BY product
        ORDER BY revenue DESC
        LIMIT 5
        """
    ).fetchall()

    orders_per_day = conn.execute(
        """
        SELECT created_at AS day, COUNT(*) AS orders, SUM(amount) AS revenue
        FROM orders
        WHERE created_at >= date('now', '-7 day')
        GROUP BY created_at
        ORDER BY created_at ASC
        """
    ).fetchall()

    conn.close()

    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "top_products": [dict(r) for r in top_products],
        "orders_per_day": [dict(r) for r in orders_per_day],
    }


if __name__ == "__main__":
    import json

    print(json.dumps(get_report_data(), indent=2))
