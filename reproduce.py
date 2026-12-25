"""Rebuild the study locally and check the published aggregates without overwriting them."""
import os
import subprocess
import sys

import duckdb

import build_review
from product_case import verify_product
import evaluate_customers
import freeze_selections
import generate_november
import review_queue
import run_backtesting
import run_performance
from src.ingest import BOOK, ROOT
from src.sensitivity import BASE


def backtest():
    verify_product()
    queue = review_queue.run(ROOT, ROOT / "outputs/review_queue")
    BASE.mkdir(parents=True, exist_ok=True)
    with duckdb.connect() as con:
        con.execute("SET VARIABLE queue_path = ?", [str(queue / "account_queue.csv")])
        con.execute((ROOT / "sql/09_backtesting.sql").read_text()).fetchall()
    run_backtesting.main()
    snapshot = freeze_selections.freeze()
    generate_november.generate()
    outcome = evaluate_customers.run(ROOT, snapshot.name, BASE / "outcomes")
    report = run_performance.main(outcome)
    files = build_review.extract(report)
    for name, text in {**files, **build_review.render(files)}.items():
        # Creation time, snapshot ID and full-report hashes are specific to each run.
        if name != "evidence/source.json" and (ROOT / name).read_text(encoding="utf8") != text:
            raise ValueError(f"{name} differs from the published study. Inspect {report}")
    print("Product summary, aggregate extracts, pages and charts match the published study.")


if __name__ == "__main__":
    os.chdir(ROOT)
    if not BOOK.is_file():
        raise SystemExit("See docs/REPRODUCE.md for the required Online Retail II workbook.")
    subprocess.run([sys.executable, "main.py", "--rebuild", "--pipeline"], check=True)
    backtest()
