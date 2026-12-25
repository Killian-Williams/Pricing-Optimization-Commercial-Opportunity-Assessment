"""Extract the original pilot from aggregate calibration results only."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUMMARY = ROOT / "evidence/hand_warmer.json"
SKU = "22632"
BANDS = ("1–11", "12–24", "25–48", "49+")


def summarize():
    source = ROOT / "outputs/segmentation/band_validation_v3.csv"
    bands = {}
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["stockcode"] != SKU:
                continue
            lo, hi = row["minquantity"], row["maxquantity"]
            label = f"{lo}–{hi}" if hi else f"{lo}+"
            if label in bands:
                raise ValueError("Duplicate pilot band")
            bands[label] = dict(purchases=int(row["total_purchases"]),
                                supported=int(row["supported_purchases"]),
                                median_gbp=row["median_price"])
    if tuple(bands) != BANDS:
        raise ValueError("Review the pilot quantity bands")
    return {"sku": SKU, "cutoff": "2011-05-31", "bands": bands}


def verify_product():
    if summarize() != json.loads(SUMMARY.read_text(encoding="utf8")):
        raise ValueError("Review the pilot summary against the new calibration export")


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, ensure_ascii=False))
