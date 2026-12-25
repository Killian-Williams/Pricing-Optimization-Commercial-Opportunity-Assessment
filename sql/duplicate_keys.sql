SELECT invoice, stockcode, COUNT(*) AS rows_per_key,
MIN(invoicedate) AS first_time, MAX(invoicedate) AS last_time,
SUM(quantity) AS units, SUM(invoice_value) AS amount
FROM invoice_products
GROUP BY invoice, stockcode HAVING COUNT(*) > 1
ORDER BY invoice, stockcode;
