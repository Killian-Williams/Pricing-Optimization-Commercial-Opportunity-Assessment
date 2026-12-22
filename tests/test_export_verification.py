import csv
import math
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from src.ingest import ROOT
from src.verify import verify


class ExportVerificationTests(unittest.TestCase):
    def test_country_and_period_medians(self):
        with TemporaryDirectory() as temp:
            stage = Path(temp)
            exports = stage / "exceptions"
            exports.mkdir()
            (stage / "audit").mkdir()
            for month in range(6, 11):
                name = f"2011-{month:02}.csv"
                copyfile(ROOT / "outputs/exceptions" / name, exports / name)
            verify(stage)

            june = exports / "2011-06.csv"
            with june.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            # Change exactly one field per row, including both directions of NULL.
            used = set()
            changes = [("country", False, "France"), ("country", False, "")]
            for field in ("earlier_median", "recent_median"):
                changes.extend([(field, False, None), (field, False, ""), (field, True, "123")])
                changes.extend([(field, True, "invalid"), (field, False, "invalid")])
            for field, missing, value in changes:
                i = next(i for i, row in enumerate(rows)
                         if i not in used and (row[field] == "") == missing and row[field] != value)
                if value is None:
                    # Even the smallest representable increase must be detected.
                    value = repr(math.nextafter(float(rows[i][field]), math.inf))
                rows[i][field] = value
                used.add(i)
            with june.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            expected = rf"Exception verification failed .*'2011-06', {len(rows)}, {len(changes)}\)"
            with self.assertRaisesRegex(ValueError, expected):
                verify(stage)
