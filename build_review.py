"""Build the portfolio from public aggregates or import a verified local run."""
import argparse
import csv
import hashlib
import io
import json
from decimal import Decimal as D
from pathlib import Path
from string import Template

from product_case import BANDS, SKU, SUMMARY
from review_figures import charts

ROOT = Path(__file__).resolve().parent
MONTHS = [f"2011-{i:02}" for i in range(6, 11)]
FIELDS = "scenario comparison_mode review_month strategy reviews returning measurable persistence_denominator persistent captured_gbp opportunity_gbp".split()


def extract(run):
    meta = json.loads((run / "run.json").read_text())
    if not meta["baseline"].startswith("baseline_") or meta["draws"] != 1000 or meta["seed"] != 22632:
        raise ValueError("Review study design and templates before switching baselines")
    result = {}
    for name in ("strategy_comparison.csv", "sensitivity_analysis.csv"):
        content = (run / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != meta["report_sha256"][name]:
            raise ValueError(f"Checksum mismatch in {name}")
        rows = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
        buf = io.StringIO()
        out = csv.DictWriter(buf, FIELDS, extrasaction="ignore", lineterminator="\n")
        out.writeheader()
        for row in rows:
            if name.startswith("strategy"):
                keep = row["review_month"] == "All" or (
                    row["comparison_mode"] == "fixed_capacity" and row["strategy"] == "pricing")
            else:
                keep = (row["comparison_mode"] == "fixed_capacity" and
                        row["review_month"] == "All" and (row["strategy"] in ("discount", "pricing")
                        or row["scenario"] == "monthly_review_capacity=5"))
            if keep:
                out.writerow(row)
        result["evidence/" + name] = buf.getvalue()
    result["evidence/source.json"] = json.dumps({
        "baseline": meta["baseline"], "created_utc": meta["created_utc"],
        "draws": meta["draws"], "seed": meta["seed"],
        "original_report_sha256": {Path(k).name: meta["report_sha256"][Path(k).name] for k in result}
    }, indent=2) + "\n"
    return result


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def render(files):
    def index(filename, keys):
        result = {}
        for row in csv.DictReader(io.StringIO(files["evidence/" + filename])):
            key = tuple(row[k] for k in keys)
            require(key not in result, f"Duplicate {key}")
            values = [D(row[k]) for k in FIELDS[4:]]
            n, returning, measured, base, persistent, gap, total = values
            require(n >= returning >= measured >= base >= persistent >= 0 and
                    n > 0 and total >= gap >= 0 and total > 0, f"Invalid {key}")
            result[key] = values
        return result

    b = index("strategy_comparison.csv", ["comparison_mode", "review_month", "strategy"])
    s = index("sensitivity_analysis.csv", ["scenario", "strategy"])
    pricing = b["fixed_capacity", "All", "pricing"]
    n, returning, measured, base, persistent, gap, total = pricing
    months = [b["fixed_capacity", m, "pricing"] for m in MONTHS]
    require([sum(col) for col in zip(*months)] == pricing, "Monthly totals disagree")
    require(len(s) == 24 and s["Baseline", "pricing"] == pricing, "Scenario mismatch")
    discount = b["fixed_capacity", "All", "discount"]
    matched = b["matched_volume", "All", "discount"]
    small = s["monthly_review_capacity=5", "pricing"]
    alt = s["monthly_review_capacity=5", "discount"]
    extra = n - small[0]
    delta = gap - small[5]
    share = sum(r[5] for r in months[-2:]) / gap
    require(discount[5] == gap == matched[5] and matched[0] == n < discount[0]
            and small[0] == alt[0] == 25 and small[6] == alt[6] == total
            and extra > 0 and delta > 0 and small[5] > alt[5] and share > D(".5")
            and s["monthly_review_capacity=20", "pricing"] == pricing,
            "Results changed materially. Reassess the recommendation before publishing.")

    def money(x):
        return f"£{x:,.2f}"

    comparison = []
    for mode, label in [("fixed_capacity", "Up to 10"), ("matched_volume", "Equal volume")]:
        for strategy in ("pricing", "discount", "revenue", "random"):
            count, *_, amount, opportunity = b[mode, "All", strategy]
            require(opportunity == total and (mode != "matched_volume" or count == n),
                    "Inconsistent comparison")
            title = "Random mean" if strategy == "random" else strategy.title()
            comparison.append(f"| {label} | {title} | {count:.0f} | {money(amount)} | "
                              f"{amount/total:.1%} | {money(amount/count)} |")
    scenarios = []
    for (name, method), row in s.items():
        if method == "pricing":
            scenarios.append(f"| {name.replace('_', ' ').replace('=', ' = ')} | {row[0]} | "
                             f"{money(row[5])} | {money(row[6])} | {row[5]/row[6]:.1%} |")
    monthly = [f"| {m} | {r[0]} | {r[2]} | {money(r[5])} | {money(r[6])} | {r[5]/r[6]:.1%} |"
               for m, r in zip(MONTHS, months)]
    values = dict(gap=money(gap), total=money(total), rate=f"{gap/total:.1%}", n=n,
                  returning=returning, measured=measured, base=base, persistent=persistent,
                  missed=money(total-gap), share=f"{share:.1%}", slots=discount[0],
                  fewer=f"{1-n/discount[0]:.0%}", small=money(small[5]),
                  smallrate=f"{small[5]/total:.1%}", retained=f"{small[5]/gap:.1%}",
                  advantage=money(small[5]-alt[5]), extra=extra, delta=money(delta),
                  marginal=money(delta/extra), review=money(small[5]/small[0]),
                  quarter=money(small[5]/small[0]/4), comparison="\n".join(comparison),
                  monthly="\n".join(monthly), scenarios="\n".join(scenarios))
    product = json.loads(SUMMARY.read_text(encoding="utf8"))
    bands = product["bands"]
    require(product["sku"] == SKU and product["cutoff"] == "2011-05-31"
            and tuple(bands) == BANDS
            and all(0 <= r["supported"] <= r["purchases"] and r["purchases"] > 0
                    for r in bands.values()), "Review the pilot coverage")
    counts = [bands[key]["supported"] for key in BANDS]
    sizes = [bands[key]["purchases"] for key in BANDS]
    prices = [D(bands[key]["median_gbp"]) for key in BANDS]
    require(all(counts[:2]) and not any(counts[2:]) and prices[0] == prices[1] > prices[3],
            "Revisit the hand warmer recommendation")
    by_price = product["by_price"]
    require(tuple(by_price) == ("1.85", "2.10") and
            all(D(price) * row["units"] == D(row["revenue_gbp"]) for price, row in by_price.items()),
            "Check pilot price points")
    for metric in ("purchases", "units", "revenue_gbp"):
        require(sum(D(r[metric]) for r in bands.values()) ==
                sum(D(r[metric]) for r in by_price.values()), f"Pilot totals differ for {metric}")
    low, high = by_price.values()
    units = low["units"] + high["units"]
    revenue = sum(D(r["revenue_gbp"]) for r in bands.values())
    largest = bands["49+"]
    require(D(largest["revenue_gbp"]) == max(D(r["revenue_gbp"]) for r in bands.values())
            and D(largest["revenue_gbp"]) == largest["units"] * prices[3],
            "Recheck the bulk order interpretation")
    values.update(units=f"{units:,}", revenue=money(revenue), low_orders=low["purchases"],
                  low_volume=f"{low['units']/units:.1%}", low_sales=money(D(low["revenue_gbp"])),
                  low_mean=f"{low['units']/low['purchases']:.1f}",
                  high_mean=f"{high['units']/high['purchases']:.1f}",
                  large_orders=largest["purchases"], large_sales=money(D(largest["revenue_gbp"])),
                  large_share=f"{D(largest['revenue_gbp'])/revenue:.1%}")
    values.update(pilot_total=sum(sizes), pilot_supported=sum(counts),
                  pilot_share=f"{sum(counts)/sum(sizes):.1%}", bulk_total=sum(sizes[2:]),
                  regular_price=money(prices[0]), bulk_price=money(prices[3]))
    pages = {path: Template((ROOT / "templates" / Path(path).name).read_text(encoding="utf-8"))
            .substitute(values) for path in ("README.md", "docs/COMMERCIAL_REVIEW.md")}
    return {**pages, **charts(s, b, product)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="Verified local performance directory")
    parser.add_argument("--check", action="store_true", help="Compare without writing")
    args = parser.parse_args()
    files = extract(args.run) if args.run else {
        "evidence/" + p.name: p.read_text(encoding="utf-8") for p in (ROOT / "evidence").glob("*.csv")}
    outputs = render(files)
    if args.run:
        outputs.update(files)
    for name, content in outputs.items():
        path = ROOT / name
        if args.check:
            require(path.read_text(encoding="utf-8") == content, f"Stale {name}")
        else:
            path.write_text(content, encoding="utf-8")
        print(name)
