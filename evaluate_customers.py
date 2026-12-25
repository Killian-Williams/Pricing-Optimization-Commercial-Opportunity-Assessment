"""Step 9.12.7: match a single frozen selection run to next-month purchases."""
import argparse
import csv
import hashlib
import json
from datetime import date, datetime
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CONTROLS = {7:(1495,1454), 8:(1429,1380), 9:(1896,1827), 10:(1753,1726), 11:(2105,2060)}
FUTURE = ("future_purchases future_revenue future_valid_purchases future_below_purchases "
          "future_financial_gap future_repricing_gap repeat_purchase gap_persisted outcome_status").split()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        yield from csv.DictReader(file)


def save(path, fields, rows):
    with path.open("w", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fields)
        writer.writeheader()
        writer.writerows(rows)


def follow_up(path, month, codes):
    by_customer = {}
    keys = set()
    valid = 0
    for row in read(path):
        key = row["invoice_id"], row["stock_code"]
        customer = row["customer_id"]
        check(customer and key[0] and key not in keys and key[1] in codes and
              row["country"] == "United Kingdom" and
              date.fromisoformat(row["invoice_date"]).strftime("%Y-%m") == month,
              f"Check {path.name}: {key}")
        keys.add(key)
        # counts, revenue, supported, actionable, actionable amount, held amount
        a = by_customer.setdefault(customer, [0,D(0),0,0,D(0),D(0)])
        a[0] += 1
        a[1] += (D(row["actual_price"])*int(row["invoice_quantity"])).quantize(D("0.000001"))
        label = row["classification"]
        if not row["reference_price"]:
            check(label=="Insufficient data" and not row["below_reference_amount"],
                  f"Unsupported row has a financial result: {key}")
            continue
        valid += 1
        a[2] += 1
        gap = D(row["below_reference_amount"])
        check(gap == max(D(0),D(row["historical_gap"])), f"Invalid amount: {key}")
        if label == "Below reference":
            check(gap>0, f"Expected positive amount: {key}")
            a[3] += 1
            a[4] += gap
        elif label == "Review possible repricing":
            a[5] += gap
        else:
            check(gap==0 and label in ("Consistent","Above reference"), f"Invalid status: {key}")
    return by_customer, (len(keys), valid)


def outcome(a, had_gap):
    purchases, revenue, supported, count, gap, held = a or [0,0,0,0,0,0]
    if not purchases:
        status = "No repeat purchase"
    elif not supported:
        status = "Insufficient evidence"
    elif count:
        status = "Actionable gap"
    else:
        status = "No actionable gap"
    return dict(zip(FUTURE, (purchases, revenue, supported, count if supported else None,
                             gap if supported else None, held if supported else None,
                             bool(purchases), bool(count) if had_gap and supported else None, status)))


def run(root, baseline, destination):
    check(Path(baseline).name==baseline and baseline.startswith("baseline_"),"Invalid baseline ID")
    frozen = root/"outputs/backtesting/frozen"/baseline
    manifest = frozen/"manifest.json"
    check(sha(manifest)==(frozen/"manifest.sha256").read_text().strip(), "Manifest changed")
    meta = json.loads(manifest.read_text(encoding="utf8"))
    check(meta["id"]==baseline, "Baseline ID does not match manifest")
    for name, digest in meta["sha256"].items():
        check(sha(frozen/name)==digest, f"Frozen input changed: {name}")
    codes = {r["stockcode"] for r in read(frozen/"config/selected_products.csv")}
    check(len(codes)==20 and "22632" not in codes,"Check frozen product list")
    future, hashes, audit = {}, {}, []
    for number, expected in CONTROLS.items():
        month = f"2011-{number:02}"
        path = root/"outputs/exceptions"/(month+".csv")
        hashes[month] = sha(path)
        future[month], counts = follow_up(path,month,codes)
        check(counts==expected and hashes[month]==sha(path), f"Check {path.name}: {counts}")
    population = {}
    for row in read(frozen/"eligible_customers.csv"):
        month, customer = row["review_month"], row["customer_id"]
        next_month = f"2011-{int(month[-2:])+1:02}"
        check(next_month==row["evaluation_month"] and (month,customer) not in population,
              "Check frozen population dates or duplicates")
        population[month,customer] = {**row, **outcome(future[next_month].get(customer),D(row["review_gap"])>0)}
    check(len(population)==3100,"Population count mismatch")
    for n in CONTROLS:
        month = f"2011-{n-1:02}"
        group = [r for (m,_),r in population.items() if m==month]
        audit.append(dict(review_month=month,evaluation_month=f"2011-{n:02}",eligible=len(group),
            no_repeat=sum(not r["repeat_purchase"] for r in group),
            insufficient=sum(r["outcome_status"]=="Insufficient evidence" for r in group),
            measurable=sum(r["future_valid_purchases"]>0 for r in group),
            actionable=sum(r["outcome_status"]=="Actionable gap" for r in group)))
    destination.mkdir(parents=True,exist_ok=True)
    result = destination/(baseline+"_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    with TemporaryDirectory(dir=destination) as tmp:
        folder = Path(tmp)/"results"
        folder.mkdir()
        save(folder/"eligible_outcomes.csv",list(next(iter(population.values()))),population.values())
        save(folder/"outcome_checks.csv",list(audit[0]),audit)
        total = 0
        with (folder/"customer_outcomes.csv").open("w",newline="",encoding="utf8") as file:
            for selection in read(frozen/"customer_selections.csv"):
                match = population[selection["review_month"],selection["customer_id"]]
                check(match["evaluation_month"]==selection["evaluation_month"],"Wrong evaluation month")
                if not total:
                    writer = csv.DictWriter(file, list(selection)+FUTURE)
                    writer.writeheader()
                writer.writerow({**selection, **{k:match[k] for k in FUTURE}})
                total += 1
        check(total==meta["controls"]["selection_rows"]==85240,"Selection count mismatch")
        (folder/"run.json").write_text(json.dumps(dict(baseline=baseline,manifest_sha256=sha(manifest),
            evaluation_sha256=hashes,selection_rows=total,eligible_rows=len(population)),indent=2))
        folder.rename(result)
    for row in audit:
        print(row["review_month"],"->",row["evaluation_month"],row["eligible"],"eligible,",
              row["measurable"],"measurable")
    print("PASS: 3,100 customer-months and 85,240 selection outcomes")
    print("Saved to",result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline",required=True)
    args = parser.parse_args()
    run(ROOT,args.baseline,ROOT/"outputs/backtesting/outcomes")
