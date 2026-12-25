import unittest

import duckdb

from src.benchmarking import benchmark, pilot_band
from src.ingest import DB
from src.validation import validate


class PricingRegression(unittest.TestCase):
    def test_workbook_controls(self):
        with duckdb.connect(str(DB), read_only=True) as con:
            validate(con)

    def test_quantity_boundaries(self):
        for low, high in [(1, 11), (12, 24), (25, 48), (49, None)]:
            for qty in (low, high or 1000):
                self.assertEqual(pilot_band(qty), (low, high))
        with self.assertRaises(ValueError):
            pilot_band(0)

    def test_peer_window_and_exclusions(self):
        cfg = dict(recent_days=14, lookback_days=56, minimum_invoices=2, minimum_customers=2)
        with duckdb.connect() as con:
            con.execute("""
                CREATE TABLE invoice_products AS
                SELECT invoice, customerid, '22632' AS stockcode, country,
                       TIMESTAMP '2011-05-01 09:00:00' - days_back * INTERVAL '1 day'
                         AS invoicedate, quantity, price
                FROM (VALUES
                    ('target', 1, 'UK', 0, 6, 2),
                    ('first', 2, 'UK', 56, 11, 3),
                    ('recent', 3, 'UK', 14, 1, 5),
                    ('old', 4, 'UK', 57, 6, 7),
                    ('same_day', 5, 'UK', 0, 6, 7),
                    ('self', 1, 'UK', 2, 6, 7),
                    ('foreign', 6, 'CH', 2, 6, 7),
                    ('other_band', 7, 'UK', 2, 12, 7)
                ) AS t(invoice, customerid, country, days_back, quantity, price)
            """)
            result = benchmark(con, "target", cfg)
            self.assertEqual(result, dict(customer=1, invoices=2, customers=2,
                                         reference=4, gap=12, recent=5, earlier=3, band="Below 12", repricing_status="Review median change"))


# Repricing, product configuration and financial controls
    def test_repricing_note(self):
        from src.benchmarking import repricing_note as note
        same = "Same median in both periods"
        review = "Review median change"
        cases = [
            (None, 1.85, None, "Insufficient comparison data"),
            (2.1, None, 2.1, "One period empty"),
            (2.1, 2.1, 2.1, same), (2.1, 2.1, 2.0, review),
            (2.1, 2.1, 2.1000004, same), (2.1, 2.1, 2.1000005, review)
        ]
        for ref, old, new, expected in cases:
            self.assertEqual(note(ref, old, new), expected)

    def test_expansion_ranges(self):
        from src.segmentation import assign, BANDS
        self.assertEqual(len(BANDS), 21)
        for sku, bands in BANDS.items():
            for low, high, name in bands:
                for q in (low, high if high else low + 100):
                    self.assertEqual(assign(sku, q), (low, high, name))
        for q in (0,-1,1.5):
            with self.assertRaises(ValueError):
                assign("22632", q)
        with self.assertRaisesRegex(ValueError, "Unconfigured"):
            assign("unknown", 1)

    def test_reject_invalid_configs(self):
        from src.segmentation import load_bands
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            config = Path(d)/"test.csv"
            for pair in ("1,3\nX,B,3,", "1,3\nX,B,5,", "1,3", "2,", "1.5,", "1,\nX,B,4,"):
                config.write_text("StockCode,BandName,MinQuantity,MaxQuantity\nX,A," + pair)
                with self.assertRaises(ValueError):
                    load_bands(config)

    def test_outcomes(self):
        from src.exceptions import amounts, classify
        self.assertEqual(amounts(None, 1, 2), (None,)*4)
        self.assertEqual(amounts(2.10, 1.85, 6)[2], 1.50)
        self.assertEqual(amounts(2, 3, 5)[2:], (-5, 0))
        self.assertEqual(classify(None,"Review median change"),"Insufficient data")
        self.assertEqual(classify(0,"Review median change"),"Review possible repricing")
        self.assertEqual(classify(0,"One period empty"),"Consistent")
        self.assertEqual(classify(1,""),"Below reference")
        self.assertEqual(classify(-1,""),"Above reference")

if __name__ == "__main__":
    unittest.main()
