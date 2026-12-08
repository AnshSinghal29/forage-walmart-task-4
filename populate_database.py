"""Load the three shipping spreadsheets into shipment_database.db."""
import csv
import sqlite3
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent


def read_csv(name):
    with open(BASE / "data" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def product_id(cur, name):
    """Return the id for a product, creating the product if needed."""
    cur.execute("INSERT OR IGNORE INTO product (name) VALUES (?)", (name,))
    cur.execute("SELECT id FROM product WHERE name = ?", (name,))
    return cur.fetchone()[0]


def add_shipment(cur, product, quantity, origin, destination):
    cur.execute(
        "INSERT INTO shipment (product_id, quantity, origin, destination) "
        "VALUES (?, ?, ?, ?)",
        (product_id(cur, product), quantity, origin, destination),
    )


def load_sheet_0(cur):
    for row in read_csv("shipping_data_0.csv"):
        add_shipment(cur, row["product"], int(row["product_quantity"]),
                     row["origin_warehouse"], row["destination_store"])


def load_sheets_1_and_2(cur):
    routes = {r["shipment_identifier"]: r for r in read_csv("shipping_data_2.csv")}
    # Each row in sheet 1 is one unit, so count rows per (shipment, product).
    quantities = Counter(
        (r["shipment_identifier"], r["product"])
        for r in read_csv("shipping_data_1.csv")
    )
    for (shipment, product), quantity in quantities.items():
        route = routes[shipment]
        add_shipment(cur, product, quantity,
                     route["origin_warehouse"], route["destination_store"])


def main():
    conn = sqlite3.connect(BASE / "shipment_database.db")
    try:
        with conn:  # one transaction: all rows are inserted, or none
            cur = conn.cursor()
            if cur.execute("SELECT COUNT(*) FROM shipment").fetchone()[0]:
                raise SystemExit("shipment table already has data; nothing inserted.")
            load_sheet_0(cur)
            load_sheets_1_and_2(cur)
            for table in ("product", "shipment"):
                count = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                print(f"{table}: {count} rows")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
