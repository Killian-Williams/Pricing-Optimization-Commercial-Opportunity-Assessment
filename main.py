import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from src.ingest import DB, ROOT, build, extract
from src.validation import validate


def rebuild():
    DB.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "work").mkdir(exist_ok=True)
    with TemporaryDirectory(dir=ROOT / "work") as directory:
        rows = Path(directory) / "transactions.csv"
        extract(rows)
        with duckdb.connect(str(DB)) as con:
            con.execute("BEGIN")
            try:
                build(con, rows)
                validate(con)
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 9.7.2 regression validation")
    parser.add_argument("--rebuild", action="store_true", help="Reimport both worksheets first")
    parser.add_argument("--pipeline", action="store_true", help="Refresh evidence and monthly exceptions")
    args = parser.parse_args()
    if args.rebuild:
        rebuild()
    with duckdb.connect(str(DB), read_only=True) as con:
        validate(con)
    print("Workbook reconciliation passed.")

    if args.pipeline:
        from src.pipeline import run
        run()
