"""Apply the full-history benchmark to UK monthly targets, preserving unknowns."""
from decimal import Decimal
from src.benchmarking import benchmark

FIELDS = ("invoice_id stock_code customer_id invoice_date country invoice_quantity "
          "quantity_band actual_price reference_price comparable_invoices comparable_customers "
          "unit_price_gap price_gap_pct historical_gap below_reference_amount "
          "comparison_status repricing_status classification earlier_median recent_median").split()


def amounts(ref, actual, qty):
    if ref is None:
        return (None,) * 4
    if ref <= 0 or actual <= 0 or qty <= 0:
        raise ValueError("Nonpositive input")
    # Remove binary floating point residue from DuckDB's weighted averages.
    ref, actual = [Decimal(str(x)).quantize(Decimal("0.000000000001"))
                   for x in (ref, actual)]
    unit = ref - actual
    gap = unit * qty
    return unit, unit / ref, gap, max(0, gap)


def classify(unit, note):
    if unit is None:
        return "Insufficient data"
    if note == "Review median change":
        return "Review possible repricing"
    if unit == 0:
        return "Consistent"
    return "Below reference" if unit > 0 else "Above reference"


def evaluate(con, cfg, month):
    targets = con.execute("""
        SELECT invoice,stockcode,customerid,invoicedate,country,quantity,bandname,price
        FROM eligible WHERE strftime(invoicedate,'%Y-%m')=? AND stockcode<>'22632'
        ORDER BY invoicedate,invoice,stockcode
    """, [month]).fetchall()
    rows = []
    for target in targets:
        inv, sku, customer, day, country, qty, band, price = target
        result = benchmark(con, inv, cfg, sku)
        ref, note = result["reference"], result["repricing_status"]
        if result["band"] != band or result["customer"] != customer:
            raise ValueError(f"Target mismatch {inv} {sku}")
        values = amounts(ref, price, qty)
        status = "Insufficient comparison data" if ref is None else "Sufficient comparison data"
        rows.append((*target, ref, result["invoices"], result["customers"], *values,
                     status, note, classify(values[0], note), result["earlier"], result["recent"]))
    if not rows or len({r[:2] for r in rows}) != len(targets):
        raise ValueError(f"Check monthly targets for {month}")
    return rows
