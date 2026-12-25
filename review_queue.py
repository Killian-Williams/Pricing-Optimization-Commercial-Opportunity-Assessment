"""Step 9.11. Run from the project root using the project's Python environment."""
import csv
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import duckdb
import yaml


def run(root, destination):
    cfg = yaml.safe_load((root / "config/settings.yaml").read_text(encoding="utf-8-sig"))
    capacity = cfg["validation"]["monthly_review_capacity"]
    if type(capacity) is not int or capacity < 1:
        raise ValueError("Check monthly_review_capacity")
    sql = (Path(__file__).parent / "sql/05_customer_analysis.sql").read_text(encoding="utf-8-sig")
    sql = sql.replace("outputs/exceptions/", (root / "outputs/exceptions").as_posix().replace("'", "''") + "/")
    with duckdb.connect(":memory:") as con:
        con.execute("SET VARIABLE capacity = " + str(capacity))
        controls = con.execute(sql).fetchall()
        expected = [(1489,1446),(1495,1454),(1429,1380),(1896,1827),(1753,1726)]
        if len(controls)!=5 or [r[2:4] for r in controls]!=expected:
            raise ValueError("Source counts differ from the verified Step 9.10 snapshot")
        for r in controls:
            if r[6] != r[7]+r[8] or r[10]>capacity:
                raise ValueError(f"Check totals and capacity for {r[0]}")
        detail = con.execute("""
            SELECT review_month, sum(assessed_purchases),sum(valid_purchases),
                   sum(historical_financial_gap),sum(review_gap),sum(historical_revenue)
            FROM product_detail GROUP BY 1 ORDER BY 1
        """).fetchall()
        accounts = con.execute("""
            SELECT review_month, sum(assessed_purchases),sum(valid_purchases),
                   sum(historical_financial_gap),sum(review_gap),sum(historical_revenue)
            FROM account_queue GROUP BY 1 ORDER BY 1
        """).fetchall()
        if detail != accounts:
            raise ValueError("Account and product totals differ")
        destination.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=destination) as folder:
            for name, order in [
                ("monthly_checks","review_month"),
                ("product_detail","review_month,customer_id,stock_code,quantity_band"),
                ("account_queue","review_month,review_rank NULLS LAST,customer_id"),
                ("shortlist","review_month,review_rank"),
                ("repricing_review","review_month,customer_id,invoice_id,stock_code")]:
                source = name if name!="repricing_review" else "purchases WHERE classification='Review possible repricing'"
                result = con.execute(f"SELECT * FROM {source} ORDER BY {order}")
                with (Path(folder)/(name+".csv")).open("w",encoding="utf8",newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow([c[0] for c in result.description])
                    writer.writerows(result.fetchall())
            output = destination / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            output.mkdir()
            for path in Path(folder).glob("*.csv"):
                path.replace(output / path.name)
        for row in controls:
            print(row[0], row[2], "purchases,", row[10], "accounts selected")
        print("Saved",output)
        return output


if __name__ == "__main__":
    root = Path.cwd()
    if not (root/"config/settings.yaml").is_file():
        raise SystemExit("Open PowerShell in the Pricing Analysis project root.")
    run(root, root/"outputs/review_queue")
