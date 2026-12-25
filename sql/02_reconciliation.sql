SELECT
    comparison_status,
    COUNT(*) AS transaction_lines,
    SUM(quantity) AS total_units,
    SUM(line_value) AS total_value

FROM clean_transactions

GROUP BY comparison_status

ORDER BY transaction_lines DESC;
