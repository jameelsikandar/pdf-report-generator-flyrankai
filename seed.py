"""Seed report.db with ~200 random orders. Safe to run twice: it always
deletes existing rows first, so the row count never doubles."""

import random
from datetime import datetime, timedelta, timezone

from db import get_conn, init_db

CUSTOMERS = [
    "Ava Khan", "Liam Torres", "Noor Ali", "Sofia Ricci", "Ethan Park",
    "Maya Singh", "Omar Farouk", "Zara Lee", "Diego Munoz", "Ines Costa",
]
PRODUCTS = ["Notebook", "Desk Lamp", "Backpack", "Water Bottle", "Headphones", "Mouse Pad"]


def seed(n_orders: int = 200):
    init_db()
    conn = get_conn()
    conn.execute("DELETE FROM orders")

    now = datetime.now(timezone.utc)
    rows = []
    for _ in range(n_orders):
        customer = random.choice(CUSTOMERS)
        product = random.choice(PRODUCTS)
        amount = round(random.uniform(5, 200), 2)
        days_ago = random.randint(0, 29)
        created_at = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        rows.append((customer, product, amount, created_at))

    conn.executemany(
        "INSERT INTO orders (customer, product, amount, created_at) VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()

    count = conn.execute("SELECT COUNT(*) AS c FROM orders").fetchone()["c"]
    conn.close()
    print(f"Seeded {count} orders.")


if __name__ == "__main__":
    seed()
