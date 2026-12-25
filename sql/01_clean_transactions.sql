CREATE OR REPLACE TABLE clean_transactions AS

SELECT
    *,
    quantity * price AS line_value,

    CASE
        WHEN source_sheet = 'Year 2009-2010' AND invoice IN (
            SELECT invoice FROM raw_retail_transactions
            WHERE source_sheet = 'Year 2010-2011'
        ) THEN 'Worksheet overlap'

        WHEN UPPER(invoice) LIKE 'C%'
            THEN 'Cancellation'

        WHEN quantity IS NULL OR price IS NULL
            THEN 'Missing transaction data'

        WHEN quantity <= 0
            THEN 'Nonpositive quantity'

        WHEN price <= 0
            THEN 'Nonpositive price'

        WHEN stockcode IN (
            'POST', 'DOT', 'M', 'D',
            'BANK CHARGES', 'AMAZONFEE', 'C2'
        )
            THEN 'Non-merchandise'

        ELSE 'Include'
    END AS comparison_status,

    CASE
        WHEN customer_id IS NOT NULL THEN 1
        ELSE 0
    END AS customer_known,

    1 AS line_count

FROM raw_retail_transactions;
