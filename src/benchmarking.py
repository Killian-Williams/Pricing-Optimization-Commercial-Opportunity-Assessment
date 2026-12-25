from decimal import Decimal, ROUND_HALF_UP

from src.segmentation import assign


def repricing_note(reference, earlier, recent):
    if reference is None:
        return "Insufficient comparison data"
    if earlier is None or recent is None:
        return "One period empty"
    delta = Decimal(str(earlier)) - Decimal(str(recent))
    rounded = delta.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    if rounded == 0:
        return "Same median in both periods"
    return "Review median change"


def pilot_band(q):
    return assign("22632", q)[:2]


def benchmark(con, invoice, cfg, stockcode="22632"):
    rows = con.execute("""
        SELECT customerid, country, CAST(invoicedate AS DATE),
            quantity, price FROM invoice_products
        WHERE invoice = ? AND stockcode = ?
    """, [str(invoice), stockcode]).fetchall()
    if len(rows) != 1: raise ValueError("Target missing or duplicated")
    cust, country, day, qty, actual = rows[0]
    if cust is None or country is None or actual <= 0:
        raise ValueError("Ineligible target")
    lo, hi, band = assign(stockcode, qty)
    n, c, median, recent, earlier = con.execute("""
        SELECT COUNT(DISTINCT invoice), COUNT(DISTINCT customerid),
            MEDIAN(price),
            MEDIAN(price) FILTER (WHERE CAST(invoicedate AS DATE)
                >= ?::DATE - ? * INTERVAL '1 day'),
            MEDIAN(price) FILTER (WHERE CAST(invoicedate AS DATE)
                < ?::DATE - ? * INTERVAL '1 day')
    FROM invoice_products WHERE stockcode = ?
        AND country = ? AND customerid <> ? AND price > 0
        AND quantity >= ? AND (? IS NULL OR quantity <= ?)
        AND CAST(invoicedate AS DATE) >= ?::DATE - ? * INTERVAL '1 day'
        AND CAST(invoicedate AS DATE) < ?::DATE
    """, [day, cfg['recent_days'], day, cfg['recent_days'],
        stockcode, country, cust, lo, hi, hi, day, cfg['lookback_days'], day]
    ).fetchall()[0]
    supported = n >= cfg['minimum_invoices'] and c >= cfg['minimum_customers']
    ref = float(median) if supported else None
    gap = (ref - float(actual)) * qty if supported else None
    return dict(customer=cust, invoices=n, customers=c, reference=ref,
                gap=gap, recent=recent, earlier=earlier, band=band,
                repricing_status=repricing_note(ref, earlier, recent))
