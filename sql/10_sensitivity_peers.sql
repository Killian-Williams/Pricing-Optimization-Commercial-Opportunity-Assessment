-- Parameters are calendar-day counts. Targets cover June through November.
WITH sales AS (
 SELECT invoice, stockcode, customerid, country, invoicedate::DATE AS day_sold,
        quantity, price, invoice_value, b.bandname
 FROM invoice_products i JOIN bands b USING(stockcode)
 WHERE i.quantity>=b.lo AND (b.hi IS NULL OR i.quantity<=b.hi)
   AND i.country='United Kingdom' AND i.customerid IS NOT NULL AND i.price>0
   AND i.invoicedate >= DATE '2011-06-01' - $lookback
   AND i.invoicedate < DATE '2011-12-01'
)
SELECT t.invoice,t.stockcode,t.customerid,t.day_sold,t.quantity,t.price,t.invoice_value,
       count(DISTINCT p.invoice) AS n, count(DISTINCT p.customerid) AS buyers,
       median(p.price) AS ref,
       median(p.price) FILTER (WHERE p.day_sold < t.day_sold-$recent) AS earlier,
       median(p.price) FILTER (WHERE p.day_sold >= t.day_sold-$recent) AS recent
FROM sales t LEFT JOIN sales p ON p.stockcode=t.stockcode AND p.country=t.country
 AND p.bandname=t.bandname AND p.customerid<>t.customerid
 AND p.day_sold>=t.day_sold-$lookback AND p.day_sold<t.day_sold
WHERE t.day_sold>=DATE '2011-06-01'
GROUP BY ALL ORDER BY t.day_sold,t.invoice,t.stockcode;
