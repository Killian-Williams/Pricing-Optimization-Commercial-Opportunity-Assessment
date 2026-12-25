"""Exercise the same import and deduplication SQL with entirely invented records."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import duckdb

from src.ingest import build


class SyntheticImport(unittest.TestCase):
    def test_overlap_weighted_price_and_exclusions(self):
        older, newer = "Year 2009-2010", "Year 2010-2011"
        with TemporaryDirectory() as temp, duckdb.connect() as con:
            path = Path(temp) / "sample.csv"
            with path.open("w", newline="", encoding="utf8") as file:
                writer = csv.writer(file)
                for sheet, invoice, units, price, hour in [
                    (older, "A", 2, 4, 10), (newer, "A", 2, 4, 10),
                    (newer, "A", 1, 1, 11), (newer, "C-test", 2, 1, 10),
                    (newer, "B", 0, 1, 10), (newer, "D", 1, 0, 10),
                ]:
                    writer.writerow([sheet, invoice, "demo", "Example", units,
                                     f"2010-12-03 {hour}:00:00", price, 1, "UK"])
            build(con, path)
            self.assertEqual(con.execute("""
                SELECT quantity, price, hour(invoicedate), source_line_count
                FROM invoice_products
            """).fetchall(), [(3, 3.0, 10, 2)])
            self.assertEqual(dict(con.execute("""
                SELECT comparison_status, count(*) FROM clean_transactions GROUP BY 1
            """).fetchall()), {"Worksheet overlap": 1, "Include": 2, "Cancellation": 1,
                               "Nonpositive quantity": 1, "Nonpositive price": 1})
