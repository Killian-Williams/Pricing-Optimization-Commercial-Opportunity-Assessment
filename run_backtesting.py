"""Generate previews only. No Step 9.10 or Step 9.11 files are overwritten."""
import csv
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from src.backtesting import FIELDS, load_population, selections

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "outputs/backtesting"
ITERATIONS = 1000


def main():
    cfg = yaml.safe_load((ROOT/"config/settings.yaml").read_text(encoding="utf-8-sig"))["validation"]
    capacity, seed = cfg["monthly_review_capacity"], cfg["random_seed"]
    if not isinstance(capacity, int) or capacity <= 0:
        raise ValueError("Invalid monthly review capacity")
    months = load_population(BASE/"eligible_customers.csv", capacity)
    expected = {f"2011-{i:02}": n for i, n in enumerate([574,559,529,722,716],6)}
    if {m:len(rows) for m,rows in months.items()} != expected:
        raise ValueError("Population differs from verified Step 9.12.4 snapshot")
    output = BASE/"step_9_12_5_preview"
    output.mkdir(exist_ok=True)
    totals = Counter()
    with TemporaryDirectory(dir=output) as temp:
        tmp = Path(temp)
        with (tmp/"selections_preview.csv").open("w",newline="",encoding="utf8") as a, \
             (tmp/"counts.csv").open("w",newline="",encoding="utf8") as b, \
             (tmp/"first_draw.csv").open("w",newline="",encoding="utf8") as d:
            full, summary, sample = map(csv.writer,(a,b,d))
            full.writerow(FIELDS)
            sample.writerow(FIELDS)
            summary.writerow(["review_month","comparison_mode","eligible","pricing","revenue",
                              "discount","random_per_draw","draws","discount_nonpositive_slots",
                              "pricing_discount_overlap"])
            for month in sorted(months):
                rows = months[month]
                if any(r["evaluation_month"] != f"2011-{int(month[-2:])+1:02}" for r in rows):
                    raise ValueError(f"Check evaluation month for {month}")
                groups, draws, extra = {}, Counter(), {}
                for mode, strategy, iteration, picks in selections(month, rows, capacity, seed, ITERATIONS):
                    ids = {r["customer_id"] for r in picks}
                    if len(ids) != len(picks) or len(ids)>capacity:
                        raise ValueError("Duplicate customer or excess capacity")
                    if strategy=="pricing":
                        if ids != {r["customer_id"] for r in rows if r["methodology_selected"].lower()=="true"}:
                            raise ValueError("Pricing selection differs from Step 9.11")
                    else:
                        target = capacity if mode=="fixed_capacity" else len(groups[mode,"pricing"])
                        if len(ids) != min(target,len(rows)):
                            raise ValueError("Wrong selection count")
                    if strategy=="discount":
                        extra[mode] = sum(r["max_discount_ratio"]<=0 for r in picks)
                    if strategy=="random":
                        draws[mode]+=1
                    groups[mode,strategy] = ids
                    for rank,r in enumerate(picks,1):
                        record = [mode,month,r["evaluation_month"],strategy,iteration,rank,
                                  *[r[f] for f in FIELDS[6:]]]
                        full.writerow(record)
                        if iteration in (None,1):
                            sample.writerow(record)
                        totals[mode]+=1
                for mode in ("fixed_capacity","matched_volume"):
                    if draws[mode]!=ITERATIONS:
                        raise ValueError("Missing random trials")
                    counts = [len(groups[mode,k]) for k in ("pricing","revenue","discount","random")]
                    overlap = len(groups[mode,"pricing"] & groups[mode,"discount"])
                    summary.writerow([month,mode,len(rows),*counts,draws[mode],extra[mode],overlap])
                    print(month, mode, "pricing/revenue/discount/random per draw:", *counts)
        for path in tmp.glob("*.csv"):
            path.replace(output/path.name)
    print(f"Checked {sum(totals.values()):,} selection rows. Saved to {output}")


if __name__=="__main__":
    main()
