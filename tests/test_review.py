import unittest
from xml.etree import ElementTree

from build_review import ROOT, render


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.files = {"evidence/" + p.name: p.read_text(encoding="utf-8")
                      for p in (ROOT / "evidence").glob("*.csv")}

    def test_public_report(self):
        pages = render(self.files)
        for name, body in pages.items():
            self.assertEqual(body, (ROOT / name).read_text(encoding="utf-8"))
        self.assertIn("£599.65", pages["README.md"])
        self.assertIn("£1.92 per additional review", pages["docs/COMMERCIAL_REVIEW.md"])

    def test_figures(self):
        pages = render(self.files)
        figures = [key for key in pages if key.endswith(".svg")]
        self.assertEqual(len(figures), 5)
        for key in figures:
            self.assertIn(key, pages["README.md"])
            self.assertEqual(ElementTree.fromstring(pages[key]).tag, "{http://www.w3.org/2000/svg}svg")
        self.assertIn("£341.31", pages["docs/figures/strategies.svg"])
        self.assertIn("£5,616.60", pages["docs/figures/price-mix.svg"])
        self.assertIn("£5,305.80", pages["docs/figures/order-revenue.svg"])
        self.assertIn("£12,090.90", pages["README.md"])
        pilot = pages["docs/figures/hand-warmer.svg"]
        self.assertIn("251 of 267", pilot)
        self.assertIn("0 of 11", pilot)
        self.assertIn("0 of 9", pilot)
        self.assertIn("368 of 418", pages["README.md"])
        self.assertIn("£17.68", pages["docs/figures/workload.svg"])

    def test_bad_monthly_total(self):
        key = "evidence/strategy_comparison.csv"
        self.files[key] = self.files[key].replace(",29.2,", ",29.3,", 1)
        with self.assertRaisesRegex(ValueError, "Monthly totals"):
            render(self.files)

    def test_changed_equal_volume_result(self):
        key = "evidence/strategy_comparison.csv"
        self.files[key] = self.files[key].replace("18,13,618.87", "18,13,617.87")
        with self.assertRaisesRegex(ValueError, "Results changed"):
            render(self.files)
