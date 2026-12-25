SELECT stockcode, quantity, COUNT(DISTINCT invoice) AS invoices,
        COUNT(DISTINCT customerid) AS customers, MEDIAN(price) AS price
FROM invoice_products
WHERE country = 'United Kingdom' AND customerid IS NOT NULL
    AND quantity > 0 AND price > 0 AND invoicedate < DATE '2011-06-01'
GROUP BY stockcode, quantity ORDER BY stockcode, quantity;
