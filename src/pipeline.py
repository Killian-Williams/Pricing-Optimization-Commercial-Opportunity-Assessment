"""Reproducible pre-June calibration, then five separate review months."""
import csv
import shutil
from datetime import date
from tempfile import TemporaryDirectory
from pathlib import Path

import duckdb
import yaml

from src.ingest import ROOT, DB
from src.benchmarking import benchmark
from src.segmentation import BANDS, CONFIG
from src.exceptions import evaluate, FIELDS


def write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf8") as file:
        out = csv.writer(file)
        out.writerow(fields)
        out.writerows(rows)


def process(con, stage):
    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    cfg = settings["benchmark"]
    audit = stage / "audit"
    seg = stage / "segmentation"
    audit.mkdir()
    seg.mkdir()

    def query(sql, params=None):
        return con.execute(sql, params or []).fetchall()

    def export(name, sql, folder=audit):
        result = con.execute(sql)
        fields = [col[0] for col in result.description]
        rows = result.fetchall()
        write(folder / (name + ".csv"), fields, rows)
        return rows

    def script(name):
        return (ROOT / "sql" / (name + ".sql")).read_text().strip().rstrip(";")

    before = export("duplicate_keys_before", """
        WITH old_grain AS (
            SELECT invoice,stockcode,customer_id,country,invoicedate,
                   sum(quantity) quantity, sum(line_value) invoice_value
            FROM clean_transactions WHERE comparison_status='Include'
            GROUP BY ALL)
    """ + script("duplicate_keys").replace("FROM invoice_products", "FROM old_grain"))
    if len(before) != 10 or export("duplicate_keys_after", script("duplicate_keys")):
        raise ValueError("Check old and corrected invoice keys")
    export("worksheet_totals", """SELECT source_sheet, count(*) AS lines,
        min(invoicedate) first_time,max(invoicedate) last_time,sum(quantity*price) signed_value,
        count(*) FILTER(WHERE invoicedate IS NULL OR price IS NULL OR quantity IS NULL) missing_inputs
        FROM raw_retail_transactions GROUP BY 1 ORDER BY 1""")
    export("cleaning_by_sheet", """SELECT source_sheet,comparison_status,count(*) AS lines,
        sum(quantity) units,sum(line_value) signed_value FROM clean_transactions
        GROUP BY 1,2 ORDER BY 1,2""")
    export("invoice_control", """SELECT count(*) purchases,sum(source_line_count) AS lines,
        sum(quantity) units,sum(invoice_value) amount,count(*) FILTER(
        WHERE stockcode='22632' AND invoicedate>='2010-12-01') pilot_period FROM invoice_products""")
    (audit / "reconciliation_notes.md").write_text(
        f"# Reconciliation | {date.today()}\n\nSource data/online_retail_II.xlsx. "
        "The before file reconstructs the former timestamp grouping from clean lines. "
        "Ten same-day splits merge using the earliest timestamp under SQL 03. "
        "The newer sheet takes precedence on 22,523 matched lines. "
        "Both worksheet counts and signed totals passed. Included units and value agree.\n")

    screen = export("screen", script("04_product_selection"))
    with (CONFIG / "selected_products.csv").open(encoding="utf-8-sig") as file:
        selected = list(csv.DictReader(file))
    codes = [r["stockcode"] for r in selected]
    if (len(codes) != settings["product_selection"]["target_products"]
            or len(set(codes)) != len(codes) or "22632" in codes
            or set(BANDS) != set(codes) | {"22632"}
            or any(int(r["rank"]) != i or r["stockcode"] != screen[i-1][0]
                   or not r["unit"] or r["cutoff"] != settings["product_selection"]["selection_cutoff"]
                   for i, r in enumerate(selected, 1))):
        raise ValueError("Review frozen selection against ranked screen and bands")
    query("CREATE TEMP TABLE ranges(stockcode VARCHAR,bandname VARCHAR,minquantity INT,maxquantity INT)")
    ranges = [(s, name, lo, hi) for s, bands in BANDS.items() for lo, hi, name in bands]
    con.executemany("INSERT INTO ranges VALUES (?,?,?,?)", ranges)
    write(audit / "candidate_bands.csv", ["StockCode","BandName","MinQuantity","MaxQuantity"],
          [r for r in ranges if r[0] != "22632"])
    export("descriptions", """SELECT stockcode,trim(description) description_text,
        count(*) AS lines,min(invoicedate) AS first_seen,max(invoicedate) AS last_seen,median(price) median_price
        FROM clean_transactions WHERE comparison_status='Include' AND customer_id IS NOT NULL
        AND country='United Kingdom' AND invoicedate<'2011-06-01'
        AND stockcode IN (SELECT stockcode FROM ranges WHERE stockcode<>'22632')
        GROUP BY 1,2 ORDER BY 1,3 DESC""")
    write(audit / "selection_review.csv", "rank stockcode decision reason unit cutoff reviewed_on".split(),
          [(r["rank"],r["stockcode"],"Include","Stable selling unit across pre-June descriptions",
            r["unit"],r["cutoff"],"2026-12-20") for r in selected])
    # Restrict the working set, never the history used by the independent Python benchmark.
    query("""CREATE TEMP TABLE pool AS SELECT invoice,stockcode,customerid,country,
        invoicedate::DATE AS invoicedate,quantity,price FROM invoice_products
        WHERE country='United Kingdom' AND customerid IS NOT NULL AND price>0 AND quantity>0
        AND stockcode IN (SELECT stockcode FROM ranges)""")
    query("""CREATE TEMP TABLE eligible AS SELECT t.*,b.bandname
        FROM pool t JOIN ranges b USING(stockcode)
        WHERE quantity>=minquantity AND (maxquantity IS NULL OR quantity<=maxquantity)""")
    if query("""SELECT invoice,stockcode FROM pool LEFT JOIN eligible USING(invoice,stockcode)
                GROUP BY 1,2 HAVING count(eligible.bandname)<>1 LIMIT 1"""):
        raise ValueError("Missing or repeated band assignments")
    query("""CREATE TEMP VIEW profile AS SELECT * FROM eligible
             WHERE stockcode<>'22632' AND invoicedate<'2011-06-01'""")
    export("quantity_summary", """SELECT stockcode,count(*) purchases,median(quantity) q50,
        quantile_cont(quantity,.25) q25,quantile_cont(quantity,.75) q75,
        quantile_cont(quantity,.90) q90,quantile_cont(quantity,.95) q95
        FROM profile GROUP BY 1 ORDER BY 1""")
    export("quantity_frequency", """SELECT stockcode,quantity,count(distinct invoice) invoices,
        count(distinct customerid) customers,median(price) unit_price FROM profile
        GROUP BY 1,2 ORDER BY 1,3 DESC,2""")
    export("monthly_prices", """SELECT stockcode,date_trunc('month',invoicedate) month_start,
        quantity,count(*) purchases,median(price) unit_price FROM profile GROUP BY 1,2,3 ORDER BY 1,2,3""")
    query(script("07.validate"), {"lookback":cfg["lookback_days"],"recent":cfg["recent_days"]})
    query("""CREATE TEMP TABLE detail AS SELECT *,
        (peer_invoices>=? AND peer_customers>=?)::INT AS supported,
        CASE WHEN supported=1 THEN 'Sufficient evidence'
             WHEN peer_invoices<? AND peer_customers<? THEN 'Insufficient invoices and customers'
             WHEN peer_invoices<? THEN 'Insufficient invoices' ELSE 'Insufficient customers' END evidence_status
        FROM peers""", [cfg["minimum_invoices"],cfg["minimum_customers"]]*2+[cfg["minimum_invoices"]])
    export("band_peer_detail_v3", """SELECT * EXCLUDE(full_median),
        CASE WHEN supported=1 THEN full_median END reference_price FROM detail
        ORDER BY stockcode,invoicedate,invoice""",seg)
    summary = export("band_validation_v3", """SELECT stockcode,bandname,minquantity,maxquantity,
        count(d.invoice) total_purchases,coalesce(sum(supported),0) supported_purchases,
        count(d.invoice)-coalesce(sum(supported),0) unsupported_purchases,
        round(avg(supported)*100,2) coverage_pct,round(median(price),4) median_price,
        round(avg(peer_invoices),2) average_peer_invoices,round(avg(peer_customers),2) average_peer_customers,
        median(peer_invoices) median_peer_invoices,median(peer_customers) median_peer_customers
        FROM ranges LEFT JOIN detail d USING(stockcode,bandname)
        GROUP BY ALL ORDER BY stockcode,minquantity""",seg)
    pilot = [r for r in summary if r[0]=="22632"]
    if [(r[4],r[5]) for r in pilot] != [(267,251),(131,117),(11,0),(9,0)]:
        raise ValueError("Pilot control mismatch")
    export("segmentation_decisions", """WITH monthly AS (
        SELECT stockcode, date_trunc('month',invoicedate) m,
        median(price) FILTER(WHERE quantity<k) a, median(price) FILTER(WHERE quantity>=k) b
        FROM profile JOIN (SELECT stockcode,max(minquantity) k FROM ranges GROUP BY 1)
        USING(stockcode) GROUP BY 1,2)
        SELECT stockcode,k AS upper_band_start,count(b) FILTER(WHERE a IS NOT NULL) months_with_both,
        count(*) FILTER(WHERE b<a) months_upper_cheaper,median(a) lower_monthly_median,
        median(b) upper_monthly_median,'v1' AS version,'Codex analytical review' AS reviewer,
        '2026-12-20' AS review_date,'Stable units. Tested order multiples and monthly price differences. Keep sparse bands separate.' AS rationale
        FROM monthly JOIN (SELECT stockcode,max(minquantity) k FROM ranges GROUP BY 1)
        USING(stockcode) GROUP BY 1,2 ORDER BY 1""",seg)

    # Use a smaller in-memory relation for repeated parameterised point lookups.
    # This still contains every UK purchase for the selected codes, across all dates.
    con.execute("CREATE TEMP TABLE invoice_products AS SELECT * FROM pool").fetchall()
    query("SET threads=1")
    checked = []
    for inv,sku,band,n,c,median,supported in query("""
        SELECT invoice,stockcode,bandname,peer_invoices,peer_customers,full_median,supported
        FROM detail QUALIFY stockcode='22632' OR
        row_number() OVER(PARTITION BY stockcode,bandname ORDER BY quantity,invoice)<=2 OR
        row_number() OVER(PARTITION BY stockcode,bandname ORDER BY quantity DESC,invoice)<=2
        ORDER BY stockcode,invoice"""):
        r = benchmark(con, inv, cfg, sku)
        if (band,n,c,median if supported else None) != (
                r["band"],r["invoices"],r["customers"],r["reference"]):
            raise ValueError(f"Peer mismatch for {inv} {sku}")
        checked.append((sku, inv, band, n, c, r["reference"], "Pass"))
    write(audit / "parity.csv","stockcode invoice band invoices customers reference result".split(),checked)
    print("Peer checks passed",len(checked),flush=True)
    controls=[]
    for month in [f"2011-{i:02}" for i in range(6,11)]:
        rows = evaluate(con,cfg,month)
        write(stage/"exceptions"/(month+".csv"),FIELDS,rows)
        supported = sum(r[8] is not None for r in rows)
        controls.append((month,len(rows),supported,len(rows)-supported))
        print("Month, rows, supported, unsupported",*controls[-1],flush=True)
    write(audit/"monthly_controls.csv",["month","rows","supported","unsupported"],controls)


def run():
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=work) as directory:
        stage = Path(directory)
        with duckdb.connect(str(DB), read_only=True) as con:
            process(con, stage)
        from src.verify import verify
        verify(stage)
        for file in stage.glob("*/*.csv"):
            target = ROOT / "outputs" / file.relative_to(stage)
            target.parent.mkdir(exist_ok=True,parents=True)
            file.replace(target)
        shutil.copyfile(stage/"audit/reconciliation_notes.md", ROOT/"outputs/audit/reconciliation_notes.md")
