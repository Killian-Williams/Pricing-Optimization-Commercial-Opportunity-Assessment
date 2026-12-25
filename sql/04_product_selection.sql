SELECT
    stockcode,

    COUNT(DISTINCT invoice)
        AS invoice_count,

    COUNT(DISTINCT customerid)
        AS customer_count,

    COUNT(DISTINCT DATE_TRUNC('month', invoicedate))
        AS active_months,

    SUM(quantity)
        AS total_units,

    SUM(invoice_value)
        AS historical_revenue

FROM invoice_products

WHERE country = 'United Kingdom'

  AND customerid IS NOT NULL

  AND invoicedate >= DATE '2010-12-01'

  AND invoicedate < DATE '2011-06-01'

GROUP BY stockcode

HAVING COUNT(DISTINCT invoice) >= 100
   AND COUNT(DISTINCT customerid) >= 30
   AND COUNT(
       DISTINCT DATE_TRUNC('month', invoicedate)
   ) >= 4

ORDER BY invoice_count DESC, stockcode;
