-- Step 9.11 | DuckDB. Run from Pricing Analysis. No persistent database changes.
-- The optional Python runner sets the capacity from settings.yaml.
CREATE OR REPLACE TEMP TABLE purchases AS
WITH inputs AS (
    SELECT invoice_id, stock_code, customer_id, country, quantity_band,
           invoice_date::DATE AS sale_day, invoice_quantity::BIGINT AS qty,
           actual_price::DECIMAL(24,12) AS actual,
           reference_price::DECIMAL(24,12) AS reference,
           unit_price_gap::DECIMAL(24,12) AS unit_gap,
           below_reference_amount::DECIMAL(28,12) AS positive_gap,
           price_gap_pct::DOUBLE AS gap_ratio, classification,
           regexp_extract(filename, '([0-9]{4}-[0-9]{2})[.]csv$', 1) AS file_month
    FROM read_csv(['outputs/exceptions/2011-06.csv','outputs/exceptions/2011-07.csv',
                   'outputs/exceptions/2011-08.csv','outputs/exceptions/2011-09.csv',
                   'outputs/exceptions/2011-10.csv'], all_varchar=true, filename=true)
)
SELECT *, strftime(sale_day, '%Y-%m') AS review_month,
       round(qty * actual, 6) AS revenue,
       reference IS NOT NULL AS valid,
       reference IS NOT NULL AND positive_gap > 0 AS below,
       classification='Below reference' AND positive_gap > 0 AS actionable
FROM inputs;

SELECT CASE WHEN count(*)<>count(DISTINCT (invoice_id,stock_code))
    OR count(DISTINCT review_month)<>5
    OR count(*) FILTER (WHERE sale_day IS NULL OR file_month<>review_month
        OR invoice_id IS NULL OR stock_code IS NULL OR customer_id IS NULL
        OR quantity_band IS NULL OR country IS DISTINCT FROM 'United Kingdom'
        OR qty IS NULL OR qty<=0 OR actual IS NULL OR actual<=0
        OR valid IS DISTINCT FROM (positive_gap IS NOT NULL)
        OR valid IS DISTINCT FROM (unit_gap IS NOT NULL)
        OR valid IS DISTINCT FROM (gap_ratio IS NOT NULL)
        OR valid IS DISTINCT FROM (classification<>'Insufficient data')
        OR positive_gap<0 OR (valid AND (reference<=0 OR
           abs(positive_gap-greatest(0,qty*unit_gap))>0.000001))
        OR (below AND classification NOT IN ('Below reference','Review possible repricing'))
        OR (classification='Below reference' AND NOT below))>0
    THEN error('Check input keys, months, prices and evidence fields') ELSE 'Inputs passed' END
FROM purchases;

-- Both levels are calculated from purchase rows. Never add product-level distinct days.
CREATE OR REPLACE TEMP TABLE metrics AS
SELECT review_month, customer_id, country, stock_code, quantity_band,
       grouping(stock_code) AS account_level,
       count(*) AS assessed_purchases, sum(revenue) AS historical_revenue,
       count(*) FILTER (WHERE valid) AS valid_purchases,
       count(*) FILTER (WHERE valid) / count(*) AS benchmark_coverage,
       count(DISTINCT sale_day) AS purchase_days,
       CASE WHEN count(reference)>0 THEN count(*) FILTER (WHERE below) END AS below_purchases,
       count(*) FILTER (WHERE below) / nullif(count(reference),0) AS recurrence_rate,
       sum(positive_gap) AS historical_financial_gap,
       avg(unit_gap) AS avg_signed_unit_gap,
       count(DISTINCT sale_day) FILTER (WHERE below) AS below_days,
       count(*) FILTER (WHERE classification='Review possible repricing') AS repricing_count,
       sum(positive_gap) FILTER (WHERE classification='Review possible repricing') AS repricing_gap,
       count(*) FILTER (WHERE actionable) AS review_purchases,
       count(DISTINCT sale_day) FILTER (WHERE actionable) AS review_days,
       count(*) FILTER (WHERE actionable) / nullif(count(reference),0) AS review_rate,
       sum(CASE WHEN actionable THEN positive_gap WHEN valid THEN 0 END) AS review_gap,
       max(gap_ratio) FILTER (WHERE valid) AS max_discount_ratio
FROM purchases
GROUP BY GROUPING SETS (
    (review_month,customer_id,country,stock_code,quantity_band),
    (review_month,customer_id,country)
);

CREATE OR REPLACE TEMP VIEW product_detail AS
SELECT * EXCLUDE(account_level) FROM metrics WHERE account_level=0;

CREATE OR REPLACE TEMP TABLE account_queue AS
WITH accounts AS (
    SELECT * EXCLUDE(stock_code,quantity_band,account_level),
        CASE WHEN valid_purchases=0 THEN 'Monitor'
             WHEN review_days>=2 THEN 'Repeated days'
             WHEN review_days=1 THEN 'Single day'
             WHEN repricing_count>0 THEN 'Check repricing'
             ELSE 'No positive gap' END AS review_reason
    FROM metrics WHERE account_level=1
), ranked AS (
    SELECT *, CASE WHEN review_gap>0 THEN
        row_number() OVER (PARTITION BY review_month ORDER BY
            (review_days>=2) DESC, review_gap DESC NULLS LAST,
            review_days DESC, review_rate DESC NULLS LAST,
            benchmark_coverage DESC, valid_purchases DESC, customer_id)
        END AS review_rank
    FROM accounts
)
SELECT *, coalesce(review_rank <= coalesce(getvariable('capacity'),10),false) AS selected
FROM ranked;

CREATE OR REPLACE TEMP VIEW shortlist AS
SELECT * FROM account_queue WHERE selected;

CREATE OR REPLACE TEMP VIEW monthly_checks AS
SELECT review_month, count(*) AS accounts, sum(assessed_purchases) AS assessed,
       sum(valid_purchases) AS supported, sum(coalesce(below_purchases,0)) AS positive_rows,
       sum(review_purchases) AS review_rows, sum(historical_financial_gap) AS total_gap,
       sum(review_gap) AS review_gap, sum(coalesce(repricing_gap,0)) AS held_gap,
       count(*) FILTER (WHERE review_days>=2) AS repeated_accounts,
       count(*) FILTER (WHERE selected) AS shortlisted
FROM account_queue GROUP BY review_month;

SELECT * FROM monthly_checks ORDER BY review_month;
