import csv
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/database/pricing_analysis.duckdb"
BOOK = ROOT / "data/online_retail_II.xlsx"
SHEETS = {"Year 2009-2010": 525461, "Year 2010-2011": 541910}
HEADER = ("Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country")


def extract(destination):
    workbook = load_workbook(BOOK, read_only=True, data_only=True)
    try:
        with destination.open("w", newline="", encoding="utf8") as file:
            writer = csv.writer(file)
            for name, expected in SHEETS.items():
                rows = workbook[name].values
                if next(rows) != HEADER:
                    raise ValueError(f"Unexpected columns in {name}")
                count = 0
                for count, row in enumerate(rows, 1):
                    writer.writerow((name, *row))
                if count != expected:
                    raise ValueError(f"{name}: expected {expected} rows, got {count}")
                print(name, count, flush=True)
    finally:
        workbook.close()


def build(con, rows):
    for name in ("00_import_transactions", "01_clean_transactions", "03_invoice_products"):
        sql = (ROOT / "sql" / (name + ".sql")).read_text()
        con.execute(sql, [str(rows)] if name.startswith("00") else []).fetchall()
    print(con.execute((ROOT / "sql/02_reconciliation.sql").read_text()).fetchall())
