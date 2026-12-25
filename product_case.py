"""Read only local monthly exports and return a small product-level summary."""
import csv
from decimal import Decimal
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUMMARY = ROOT / "evidence/jumbo_bag.json"


def summarize():
    bands = {name: {"purchases": 0, "below": 0} for name in ("1-99", "100+")}
    buyers = set()
    gap = Decimal(0)
    for month in range(6, 11):
        path = ROOT / f"outputs/exceptions/2011-{month:02}.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["stock_code"] != "85099B":
                    continue
                group = bands[row["quantity_band"]]
                if row["classification"] not in ("Below reference", "Above reference", "Consistent"):
                    raise ValueError("Revisit the product denominators before publishing")
                group["purchases"] += 1
                if row["classification"] == "Below reference":
                    group["below"] += 1
                    buyers.add(row["customer_id"])
                    gap += Decimal(row["below_reference_amount"])
    if len(buyers) < 5 or "" in buyers:
        raise ValueError("Insufficient independent accounts for the product example")
    return {"sku": "85099B", "period": "2011-06 to 2011-10", "bands": bands,
            "accounts_below": len(buyers), "gap_gbp": f"{gap:.2f}"}


def verify_product():
    if summarize() != json.loads(SUMMARY.read_text(encoding="utf8")):
        raise ValueError("Review the product summary against the new monthly exports")


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
