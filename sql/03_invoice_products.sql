CREATE OR REPLACE TABLE invoice_products AS
SELECT invoice, stockcode, customer_id AS customerid, country,
       MIN(invoicedate) AS invoicedate, SUM(quantity) AS quantity,
       SUM(line_value) AS invoice_value,
       SUM(line_value) / NULLIF(SUM(quantity), 0) AS price,
       COUNT(*) AS source_line_count
FROM clean_transactions
WHERE comparison_status = 'Include'
GROUP BY invoice, stockcode, customer_id, country, invoicedate::DATE;
