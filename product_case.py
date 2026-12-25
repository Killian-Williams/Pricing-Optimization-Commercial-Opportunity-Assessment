"""Extract the original pilot as aggregate counts and values from local calibration files."""
import csv
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUMMARY = ROOT / "evidence/hand_warmer.json"
SKU = "22632"
BANDS = ("1–11", "12–24", "25–48", "49+")


def summarize():
    source = ROOT / "outputs/segmentation/band_validation_v3.csv"
    bands = {}
    by_size = {}
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["stockcode"] != SKU:
                continue
            lo, hi = row["minquantity"], row["maxquantity"]
            label = f"{lo}–{hi}" if hi else f"{lo}+"
            if label in bands:
                raise ValueError("Duplicate pilot band")
            by_size[row["bandname"]] = label
            bands[label] = dict(purchases=int(row["total_purchases"]),
                                supported=int(row["supported_purchases"]),
                                median_gbp=row["median_price"])
    if tuple(bands) != BANDS:
        raise ValueError("Review the pilot quantity bands")
    # Keep only separate marginal totals. Never publish invoice or customer identifiers.
    by_price = {}
    for band in bands.values():
        band.update(units=0, revenue_gbp=Decimal(0))
    detail = source.with_name("band_peer_detail_v3.csv")
    with detail.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["stockcode"] != SKU:
                continue
            units = int(row["quantity"])
            raw = Decimal(row["price"])
            price = raw.quantize(Decimal("0.01"))
            if abs(raw - price) > Decimal("1e-10") or units <= 0:
                raise ValueError("Check fractional penny prices or nonpositive units")
            group = by_price.setdefault(str(price), dict(purchases=0, units=0, revenue_gbp=Decimal(0)))
            group["purchases"] += 1
            for bucket in (group, bands[by_size[row["bandname"]]]):
                bucket["units"] += units
                bucket["revenue_gbp"] += units * price
    for bucket in (*bands.values(), *by_price.values()):
        bucket["revenue_gbp"] = str(bucket["revenue_gbp"])
    return {"sku": SKU, "cutoff": "2011-05-31", "bands": bands,
            "by_price": dict(sorted(by_price.items()))}


def verify_product():
    if summarize() != json.loads(SUMMARY.read_text(encoding="utf8")):
        raise ValueError("Review the pilot summary against the new calibration export")


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, ensure_ascii=False))
