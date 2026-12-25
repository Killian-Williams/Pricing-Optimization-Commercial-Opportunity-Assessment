"""Step 9.12.3: assess November without adding a sixth review month."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import yaml

from src.ingest import DB
from src.segmentation import BANDS
from src.exceptions import FIELDS, evaluate

ROOT = Path(__file__).resolve().parent


def generate():
    config = ROOT / "config"
    settings = yaml.safe_load((config / "settings.yaml").read_text(encoding="utf-8-sig"))
    cfg = settings["benchmark"]
    if tuple(cfg[k] for k in ("lookback_days", "recent_days", "minimum_invoices",
                              "minimum_customers")) != (56, 14, 10, 3):
        raise ValueError("Check the frozen benchmark settings")
    with (config / "selected_products.csv").open(encoding="utf-8-sig") as f:
        products = [r["stockcode"] for r in csv.DictReader(f)]
    if len(products) != 20 or len(set(products)) != 20 or "22632" in products:
        raise ValueError("Expected 20 unique expansion products, excluding the pilot")
    audit = (ROOT / "sql/08_verify_exceptions.sql").read_text(encoding="utf-8-sig")
    if "2011-*.csv" in audit:
        raise ValueError("Install the included five-month SQL verifier first")
    # Retain all relevant history. evaluate selects only November targets.
    with duckdb.connect(str(DB), read_only=True) as con:
        con.execute("SET threads=1")
        con.execute("CREATE TEMP TABLE bands(stockcode VARCHAR, lo INT, hi INT, bandname VARCHAR)")
        con.executemany("INSERT INTO bands VALUES (?,?,?,?)",
                        [(sku, *band) for sku in products for band in BANDS[sku]])
        con.execute("""
            CREATE TEMP TABLE pool AS
            SELECT invoice, stockcode, customerid, country, invoicedate::DATE AS invoicedate,
                   quantity, price FROM invoice_products
            WHERE country='United Kingdom' AND customerid IS NOT NULL
              AND quantity>0 AND price>0 AND invoicedate<DATE '2011-12-01'
              AND stockcode IN (SELECT stockcode FROM bands)
        """)
        con.execute("""
            CREATE TEMP TABLE eligible AS
            SELECT p.*, b.bandname FROM pool p JOIN bands b USING(stockcode)
            WHERE quantity>=lo AND (hi IS NULL OR quantity<=hi)
        """)
        con.execute("CREATE TEMP TABLE invoice_products AS SELECT * FROM pool")
        rows = evaluate(con, cfg, "2011-11")
    directory = ROOT / "outputs/exceptions"
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as tmp:
        output = Path(tmp) / "2011-11.csv"
        with output.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(FIELDS)
            writer.writerows(rows)
        # Recompute from the original database using the project's independent SQL.
        audit = audit.replace("DATE '2011-06-01' AND DATE '2011-10-31'",
                              "DATE '2011-11-01' AND DATE '2011-11-30'")
        start = audit.index("FROM read_csv([")
        end = audit.index("],", start) + 1
        audit = audit[:start] + "FROM read_csv('" + output.as_posix().replace("'", "''") + "'" + audit[end:]
        audit = audit.replace("'config/", "'" + config.as_posix().replace("'", "''") + "/")
        with duckdb.connect(str(DB), read_only=True) as con:
            checks = con.execute(audit).fetchall()
        if checks != [("2011-11", len(rows), 0)]:
            raise ValueError(f"November checks failed {checks}")
        output.replace(directory / output.name)
    supported = sum(r[FIELDS.index("reference_price")] is not None for r in rows)
    print(f"November: {len(rows)} purchases, {supported} supported, "
          f"{len(rows)-supported} unsupported, 0 discrepancies")
    print(directory / "2011-11.csv")


if __name__ == "__main__":
    generate()
