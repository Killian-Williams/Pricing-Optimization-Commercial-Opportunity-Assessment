"""Check the Git index without reading the contents of any private output."""
import csv
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_CSV = {
    "config/ProductBands.csv", "config/selected_products.csv",
    "evidence/strategy_comparison.csv", "evidence/sensitivity_analysis.csv",
}


class PublicationTests(unittest.TestCase):
    def test_public_columns(self):
        for name in PUBLIC_CSV:
            with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
                fields = next(csv.reader(stream))
                for field in fields:
                    self.assertNotIn(field.lower().replace("_", ""), {
                        "invoice", "invoiceid", "invoiceno", "customerid", "accountid",
                    }, name)

    @unittest.skipUnless((ROOT / ".git").exists() and shutil.which("git"), "Needs a Git checkout")
    def test_tracked_files(self):
        files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
        for name in filter(None, files):
            path = Path(name)
            self.assertNotIn(path.parts[0].lower(), {"data", "outputs", "work"}, name)
            self.assertNotIn(path.suffix.lower(), {
                ".xlsx", ".xls", ".xlsm", ".duckdb", ".wal", ".parquet", ".zip", ".db",
            }, name)
            if path.suffix.lower() == ".csv":
                self.assertIn(name, PUBLIC_CSV)
