"""Frozen quantity ranges shared by single-invoice and batch processing."""
import csv
from collections import defaultdict
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / "config"


def load_bands(path=CONFIG / "ProductBands.csv"):
    result = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            sku, name, low, high = (row[k].strip() for k in
                ("StockCode", "BandName", "MinQuantity", "MaxQuantity"))
            if not sku or not name or not low.isdecimal() or (high and not high.isdecimal()):
                raise ValueError(f"Invalid band {row}")
            result[sku].append((int(low), int(high) if high else None, name))
    if not result:
        raise ValueError("Empty band configuration")
    for sku, bands in result.items():
        bands.sort(key=lambda b: b[0])
        expected, names = 1, set()
        for low, high, name in bands:
            if low != expected or name in names or (high is not None and high < low):
                raise ValueError(f"Invalid ranges or labels for {sku}")
            expected = high + 1 if high is not None else None
            names.add(name)
        if expected is not None:
            raise ValueError(f"Missing open range for {sku}")
    return dict(result)


BANDS = load_bands()


def assign(stockcode, quantity):
    if not isinstance(quantity, int) or quantity <= 0:
        raise ValueError("Expected positive integer units")
    if stockcode not in BANDS:
        raise ValueError(f"Unconfigured product {stockcode}")
    return next(b for b in BANDS[stockcode] if b[1] is None or quantity <= b[1])
