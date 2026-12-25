"""Check batch results against independent SQL over the persistent database."""
from pathlib import Path
import csv
import duckdb
from src.ingest import ROOT, DB


def verify(stage):
    sql = (ROOT / "sql/08_verify_exceptions.sql").read_text(encoding="utf-8-sig")
    for folder, path in (("config/", ROOT/"config"), ("outputs/exceptions/", stage/"exceptions")):
        sql = sql.replace("'" + folder, "'" + path.as_posix().replace("'", "''") + "/")
    with duckdb.connect(str(DB), read_only=True) as con:
        controls = con.execute(sql).fetchall()
    if ([r[0] for r in controls] != [f"2011-{m:02}" for m in range(6,11)]
            or any(row[2] for row in controls)):
        raise ValueError(f"Exception verification failed {controls}")
    with (stage/"audit"/"exception_checks.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["month","purchases","discrepancies"])
        writer.writerows(controls)
    print("Independent SQL verification passed for",sum(r[1] for r in controls),"purchases")


if __name__ == "__main__":
    verify(ROOT/"outputs")
