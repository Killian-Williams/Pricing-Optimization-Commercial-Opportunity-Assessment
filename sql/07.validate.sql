-- Pipeline supplies ranges, eligible purchases and the benchmark settings.
-- Day boundaries are inclusive at the start and exclusive at the end.
CREATE OR REPLACE TEMP TABLE peers AS
SELECT t.*,
       COUNT(DISTINCT p.invoice) AS peer_invoices,
       COUNT(DISTINCT p.customerid) AS peer_customers,
       MEDIAN(p.price) AS full_median,
       MEDIAN(p.price) FILTER (WHERE p.invoicedate >= t.invoicedate - $recent) AS recent,
       MEDIAN(p.price) FILTER (WHERE p.invoicedate < t.invoicedate - $recent) AS earlier
FROM eligible t LEFT JOIN eligible p
  ON t.stockcode=p.stockcode AND t.bandname=p.bandname
 AND t.country=p.country AND t.customerid<>p.customerid
 AND p.invoicedate >= t.invoicedate - $lookback
 AND p.invoicedate < t.invoicedate
WHERE t.invoicedate >= DATE '2009-12-01' + $lookback
  AND t.invoicedate < DATE '2011-06-01'
GROUP BY ALL;
