"""Compare the latest report against a separate aggregation of the outcome CSVs."""
import unittest
import duckdb
from src.sensitivity import BASE, records, digest
import json


class SavedPerformance(unittest.TestCase):
    def test_report(self):
        path = sorted((BASE/"performance").glob("run_*"))[-1]
        metadata=json.loads((path/"run.json").read_text())
        for name,sha in metadata["report_sha256"].items():
            self.assertEqual(digest(path/name),sha)
        with duckdb.connect(":memory:") as con:
            data=con.execute("""
                SELECT comparison_mode,coalesce(review_month,'All'),strategy,
                    coalesce(random_iteration,0),count(*),sum(repeat_purchase::int),
                    count(future_financial_gap),sum(future_purchases),sum(future_valid_purchases),
                    count(gap_persisted),sum(gap_persisted::int),sum(future_financial_gap)
                FROM read_csv_auto(?) GROUP BY GROUPING SETS (
                (comparison_mode,review_month,strategy,random_iteration),
                (comparison_mode,strategy,random_iteration))
            """,[str(BASE/"outcomes"/metadata["outcomes"]/"customer_outcomes.csv")]).fetchall()
            gold={tuple(row[:4]):row[4:] for row in data}
            self.assertEqual(len(gold),12036)
            test=list(records(path/"random_trials.csv"))
            test.extend(r for r in records(path/"strategy_comparison.csv") if r["strategy"]!="random")
            for r in test:
                key=(r["comparison_mode"],r["review_month"],r.get("strategy","random"),int(r.get("iteration",0)))
                n,t,m,p,v,h,g,x=gold.pop(key)
                for col,expected in dict(reviews=n,returning=t,measurable=m,purchases=p,supported=v,
                    repeat_rate=t/n,persistence_rate=g/h if h else None,benchmark_coverage=v/p if p else None,
                    captured_gbp=x,gap_per_review_gbp=x/n if x is not None else None).items():
                    if expected is None:
                        self.assertEqual(r[col],"")
                    else:
                        self.assertAlmostEqual(float(r[col]),expected)
            self.assertFalse(gold)
            sensitivity=list(records(path/"sensitivity_analysis.csv"))
            self.assertEqual(len(sensitivity),528)
            self.assertEqual(len({r["scenario"] for r in sensitivity}),11)
            for r in sensitivity:
                for field in ("capture_rate","repeat_rate","persistence_rate","benchmark_coverage"):
                    if r[field]:
                        self.assertTrue(0<=float(r[field])<=1)
