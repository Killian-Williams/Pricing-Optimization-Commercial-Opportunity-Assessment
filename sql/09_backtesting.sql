-- Step 9.12.4. Run from the Pricing Analysis project root.
-- Keep this specific Step 9.11 snapshot fixed for all four strategies.
CREATE OR REPLACE TEMP TABLE review_population AS
SELECT *
FROM read_csv(getvariable('queue_path'),
              types={'review_month':'VARCHAR', 'customer_id':'VARCHAR',
                     'valid_purchases':'INTEGER', 'selected':'BOOLEAN'})
WHERE review_month BETWEEN '2011-06' AND '2011-10'
  AND country = 'United Kingdom';

SELECT CASE WHEN count(DISTINCT review_month) <> 5
  OR count(*) <> count(DISTINCT (review_month, customer_id))
  OR count(*) FILTER (WHERE customer_id IS NULL OR valid_purchases IS NULL
       OR valid_purchases < 0 OR valid_purchases > assessed_purchases
       OR (selected AND valid_purchases = 0)) > 0
  THEN error('Check missing months, duplicate accounts or invalid benchmark counts')
  ELSE 'Population checks passed' END
FROM review_population;

CREATE OR REPLACE TEMP TABLE eligible_customers AS
SELECT review_month,
       strftime(strptime(review_month, '%Y-%m') + INTERVAL '1 month', '%Y-%m') AS evaluation_month,
       customer_id, country, assessed_purchases, valid_purchases, benchmark_coverage,
       historical_revenue, max_discount_ratio, review_gap, review_days, review_rate,
       review_rank AS methodology_rank, selected AS methodology_selected
FROM review_population
WHERE valid_purchases >= 1;

COPY (SELECT * FROM eligible_customers ORDER BY review_month, customer_id)
TO 'outputs/backtesting/eligible_customers.csv' (HEADER, DELIMITER ',');

SELECT review_month, count(*) AS all_accounts,
       count(*) FILTER (WHERE valid_purchases >= 1) AS eligible,
       count(*) FILTER (WHERE valid_purchases = 0) AS excluded,
       count(*) FILTER (WHERE selected) AS shortlisted
FROM review_population GROUP BY review_month ORDER BY review_month;
