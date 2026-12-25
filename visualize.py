import csv, sys
from pathlib import Path
import matplotlib.pyplot as plt

# 1. Set the StockCode filter (set to None to include all rows)
target_stock_code = sys.argv[1] if len(sys.argv)>1 else "22632"

bands = []
coverage_pct = []
supported = []
unsupported = []

with open(Path(__file__).parent / "outputs/segmentation/band_validation_v3.csv", mode="r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in sorted(reader, key=lambda r: int(r["minquantity"])):
        # Apply StockCode filter
        if target_stock_code and row.get("stockcode") != target_stock_code:
            continue

        bands.append(row["bandname"])
        coverage_pct.append(float(row["coverage_pct"] or "nan"))
        supported.append(float(row["supported_purchases"]))
        unsupported.append(float(row["unsupported_purchases"]))

# Create a figure with 2 side-by-side subplots
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

# --- Chart 1: Reference-Price Coverage by Quantity Band ---
bars1 = ax1.bar(bands, coverage_pct, color="#4C72B0")
ax1.set_title("Reference-Price Coverage by Quantity Band", fontsize=12, fontweight="bold")
ax1.set_xlabel("BandName", fontsize=11)
ax1.set_ylabel("Coverage percentage", fontsize=11)
ax1.set_ylim(0, 100)
ax1.tick_params(axis="x", rotation=45)

# Enable percentage data labels above each bar
ax1.bar_label(bars1, fmt="%.1f%%", padding=3)

# --- Chart 2: Supported vs. Unsupported Purchases (Stacked Column) ---
bars_sup = ax2.bar(bands, supported, label="Supported purchases", color="#55A868")
bars_unsup = ax2.bar(bands, unsupported, bottom=supported, label="Unsupported purchases", color="#C44E52")

ax2.set_title("Supported vs. Unsupported Purchases", fontsize=12, fontweight="bold")
ax2.set_xlabel("BandName", fontsize=11)
ax2.set_ylabel("Purchases", fontsize=11)
ax2.tick_params(axis="x", rotation=45)
ax2.legend()

# Optional: Add data labels inside the stacked segments
ax2.bar_label(bars_sup, label_type="center", color="white", fontweight="bold")
ax2.bar_label(bars_unsup, label_type="center", color="white", fontweight="bold")

fig.suptitle("Stock code " + target_stock_code)
plt.tight_layout()
plt.show()
