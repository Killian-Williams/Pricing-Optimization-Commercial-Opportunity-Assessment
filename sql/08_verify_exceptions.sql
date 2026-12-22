-- Independent audit from the persisted table and frozen ranges. Run from project root.
WITH source AS (
 SELECT i.invoice,i.stockcode,i.customerid,i.country,i.invoicedate::DATE AS day_of_sale,
        i.quantity,i.price,b.BandName
 FROM invoice_products i
 JOIN read_csv('config/ProductBands.csv',all_varchar=true) b
   ON i.stockcode=b.StockCode AND i.quantity>=b.MinQuantity::INTEGER
  AND (b.MaxQuantity IS NULL OR i.quantity<=b.MaxQuantity::INTEGER)
 WHERE i.country='United Kingdom' AND customerid IS NOT NULL AND price>0 AND quantity>0
   AND i.stockcode IN (SELECT stockcode FROM read_csv('config/selected_products.csv',all_varchar=true))
), controls AS (
 SELECT t.* EXCLUDE(country),t.country AS expected_country,
        count(distinct p.invoice) n,count(distinct p.customerid) buyers,
        median(p.price) AS med,
        median(p.price) FILTER(WHERE p.day_of_sale>=t.day_of_sale-14) recent,
        median(p.price) FILTER(WHERE p.day_of_sale<t.day_of_sale-14) earlier
 FROM source t LEFT JOIN source p
   ON p.stockcode=t.stockcode AND p.BandName=t.BandName AND p.customerid<>t.customerid
  AND p.day_of_sale BETWEEN t.day_of_sale-56 AND t.day_of_sale-1
 WHERE t.day_of_sale BETWEEN DATE '2011-06-01' AND DATE '2011-10-31'
 GROUP BY ALL
), output_rows AS (
 SELECT *,count(*) OVER(PARTITION BY invoice_id,stock_code) copies
 FROM read_csv(['outputs/exceptions/2011-06.csv',
     'outputs/exceptions/2011-07.csv',
     'outputs/exceptions/2011-08.csv',
     'outputs/exceptions/2011-09.csv',
     'outputs/exceptions/2011-10.csv'],all_varchar=true,filename=true)
), checks AS (
 SELECT *, CASE WHEN n<10 OR buyers<3 THEN 'Insufficient comparison data'
                WHEN recent IS NULL OR earlier IS NULL THEN 'One period empty'
                WHEN round(earlier-recent,6)=0 THEN 'Same median in both periods'
                ELSE 'Review median change' END expected_note
 FROM controls FULL JOIN output_rows ON invoice=invoice_id AND stockcode=stock_code
)
SELECT strftime(day_of_sale,'%Y-%m') AS period,count(*) AS purchases,
 count(*) FILTER(WHERE invoice IS NULL OR invoice_id IS NULL OR copies<>1
 OR NOT ends_with(filename,strftime(day_of_sale,'%Y-%m')||'.csv')
 OR expected_country IS DISTINCT FROM country
 OR (earlier_median IS NOT NULL AND TRY_CAST(earlier_median AS DOUBLE) IS NULL)
 OR (recent_median IS NOT NULL AND TRY_CAST(recent_median AS DOUBLE) IS NULL)
 OR earlier IS DISTINCT FROM TRY_CAST(earlier_median AS DOUBLE)
 OR recent IS DISTINCT FROM TRY_CAST(recent_median AS DOUBLE)
 OR customerid IS DISTINCT FROM customer_id::INT OR quantity IS DISTINCT FROM invoice_quantity::BIGINT
 OR day_of_sale IS DISTINCT FROM invoice_date::DATE OR BandName IS DISTINCT FROM quantity_band
 OR comparison_status IS DISTINCT FROM (CASE WHEN n>=10 AND buyers>=3 THEN 'Sufficient comparison data' ELSE 'Insufficient comparison data' END)
 OR classification IS DISTINCT FROM (CASE WHEN n<10 OR buyers<3 THEN 'Insufficient data'
    WHEN expected_note='Review median change' THEN 'Review possible repricing'
    WHEN round(med,12)=round(price,12) THEN 'Consistent'
    WHEN med>price THEN 'Below reference' ELSE 'Above reference' END)
 OR n IS DISTINCT FROM comparable_invoices::INT OR buyers IS DISTINCT FROM comparable_customers::INT
 OR price IS DISTINCT FROM actual_price::DOUBLE OR expected_note IS DISTINCT FROM repricing_status
 OR (n>=10 AND buyers>=3 AND (med IS DISTINCT FROM reference_price::DOUBLE
 OR unit_price_gap IS NULL OR price_gap_pct IS NULL OR historical_gap IS NULL OR below_reference_amount IS NULL
 OR abs(unit_price_gap::DOUBLE-(med-price))>0.00000001
 OR abs(price_gap_pct::DOUBLE-(med-price)/med)>0.00000001
 OR abs(historical_gap::DOUBLE-(med-price)*quantity)>0.000001
 OR abs(below_reference_amount::DOUBLE-greatest(0,(med-price)*quantity))>0.000001))
 OR ((n<10 OR buyers<3) AND coalesce(reference_price,unit_price_gap,price_gap_pct,
                                   historical_gap,below_reference_amount) IS NOT NULL)
 ) AS discrepancies
FROM checks GROUP BY 1 ORDER BY 1;
