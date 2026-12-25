"""Workbook-level controls. Individual records stay in the local database."""


def validate(con):
    duplicates = con.execute("""
        SELECT invoice, stockcode, COUNT(*)
        FROM invoice_products GROUP BY invoice, stockcode
        HAVING COUNT(*) > 1 LIMIT 10
    """).fetchall()
    if duplicates:
        raise ValueError("Duplicate invoice-product keys")

    totals_ip = con.execute("""
        SELECT SUM(source_line_count), SUM(quantity), SUM(invoice_value)
        FROM invoice_products
    """).fetchall()[0]
    from decimal import Decimal
    if totals_ip != (1015223, 11222136, Decimal("19723779.567")):
        raise ValueError(f"Unexpected invoice totals: {totals_ip}")

    expected = {"Year 2009-2010": (525461, Decimal("9539484.634")),
                "Year 2010-2011": (541910, Decimal("9747765.934"))}
    for table in ("raw_retail_transactions", "clean_transactions"):
        rows = con.execute(f"""
            SELECT source_sheet, count(*), sum(quantity*price),
                   count(*) FILTER (WHERE invoicedate IS NULL OR price IS NULL
                                    OR quantity IS NULL)
            FROM {table} GROUP BY 1
        """).fetchall()
        if {s: (n, v) for s, n, v, missing in rows if not missing} != expected or len(rows)!=2:
            raise ValueError(f"{table} reconciliation failed {rows}")
    controls = con.execute("""
        SELECT count(*), min(invoicedate)::DATE, max(invoicedate)::DATE,
               count(*) FILTER (WHERE stockcode='22632' AND invoicedate>='2010-12-01'),
               (SELECT count(*) FROM clean_transactions
                WHERE comparison_status='Worksheet overlap')
        FROM invoice_products
    """).fetchall()[0]
    if tuple(map(str, controls)) != ("992190","2009-12-01","2011-12-09","392","22523"):
        raise ValueError(f"Unexpected workbook controls {controls}")
    included = con.execute("""
        SELECT count(*),sum(quantity),sum(line_value) FROM clean_transactions
        WHERE comparison_status='Include'
    """).fetchall()[0]
    if included != totals_ip:
        raise ValueError("Included lines, units or sales changed")
    # EXCEPT ALL checks the number of copies as well as the transaction fields.
    unmatched = con.execute("""
        SELECT invoice, stockcode, quantity, price, customer_id, country, invoicedate
        FROM clean_transactions WHERE comparison_status='Worksheet overlap'
        EXCEPT ALL
        SELECT invoice, stockcode, quantity, price, customer_id, country, invoicedate
        FROM clean_transactions WHERE source_sheet='Year 2010-2011'
        LIMIT 1
    """).fetchall()
    if unmatched:
        raise ValueError("Unmatched transaction in overlapping invoices")
