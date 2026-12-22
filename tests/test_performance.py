import unittest
from unittest.mock import patch
from src.performance import counts, metrics, gain, pool
from src.sensitivity import scenarios, customers, simulate
from datetime import date
from decimal import Decimal
from src.backtesting import selections


class PerformanceTests(unittest.TestCase):
    def test_simulation_requires_at_least_one_supported_purchase(self):
        params = dict(minimum_invoices=10, minimum_customers=3, monthly_review_capacity=10)
        peers = [
            (f"{month}-{buyer}-{i}", "X", buyer, date(2011, month, i+1),
             1, 2, Decimal("2"), invoices, 3, 2, 2, 2)
            for month in range(6, 12)
            for buyer, support in [(1, [9]), (2, [9, 10]), (3, [10, 11])]
            for i, invoices in enumerate(support)
        ]
        buyers = customers(peers, params)

        def check_pool(month, pool, *args):
            self.assertCountEqual([r["customer_id"] for r in pool], ["2", "3"], month)
            return selections(month, pool, *args)

        with patch("src.sensitivity.selections", side_effect=check_pool):
            population, _ = simulate(buyers, params, seed=22632, draws=1)
        self.assertEqual(set(population), {f"2011-{m:02}" for m in range(6, 11)})
        for month, accounts in population.items():
            self.assertEqual(set(accounts), {"2", "3"}, month)

    def test_missing_and_zero(self):
        missing = counts([(0,0,0,True),(1,0,0,True)])
        score = metrics(missing,missing)
        self.assertIsNone(score["captured_gbp"])
        self.assertIsNone(score["persistence_rate"])
        self.assertEqual(score["repeat_rate"],.5)
        valid = counts([(1,1,0,True)])
        self.assertEqual(metrics(valid,valid)["captured_gbp"],0)
        self.assertIsNone(metrics(valid,valid)["capture_rate"])
        self.assertIsNone(gain(2,0))

    def test_pooled_rates(self):
        a = counts([(2,1,20,True)])
        b = counts([(1,1,0,True),(0,0,0,True),(3,1,4,False)])
        group=pool([a,b])
        score=metrics(group,pool([group,counts([(1,1,6,True)])]))
        self.assertEqual(score["persistence_rate"],.5)
        self.assertEqual(score["capture_rate"],.8)
        self.assertEqual(score["benchmark_coverage"],.5)
        self.assertEqual(score["gap_per_review_gbp"],6)
        self.assertEqual(score["repeat_rate"],.75)

    def test_one_change(self):
        params=dict(lookback_days=56,recent_days=14,minimum_invoices=10,minimum_customers=3,
                    monthly_review_capacity=10)
        variants=list(scenarios(params))
        self.assertEqual(len(variants),11)
        for _,case in variants[1:]:
            self.assertEqual(sum(case[k]!=v for k,v in params.items()),1)

    def test_support_and_repricing(self):
        row=("I","X",1,date(2011,6,1),6,1.85,Decimal("11.1"),10,3,2.1,2.1,2.1)
        def evaluate(row, minimum):
            return customers([row],dict(minimum_invoices=minimum,minimum_customers=3))["2011-06"]["1"]
        self.assertEqual(evaluate(row,10)["review_gap"],Decimal("1.50"))
        self.assertEqual(evaluate(row,11)["valid"],0)
        self.assertEqual(evaluate(row[:-1]+(2.2,),10)["review_gap"],0)

    def test_paired_simulations(self):
        rows=[dict(customer_id=str(i),rank=i if i<4 else None,historical_revenue=i,
                   max_discount_ratio=i) for i in range(1,15)]
        groups=list(selections("2011-06",rows,5,22632,2))
        self.assertEqual(groups[6][3][:3],groups[7][3])
        self.assertEqual(len(set(r["customer_id"] for r in groups[6][3])),5)
