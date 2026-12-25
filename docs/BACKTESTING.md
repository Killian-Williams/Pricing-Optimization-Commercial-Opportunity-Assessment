# Step 9.12 | Retrospective backtest

Follow the [reproduction guide](REPRODUCE.md) to create a fresh baseline. To repeat only the performance stage, pass the matching local outcome folder to `python run_performance.py`. The program reads DuckDB in read-only mode. It checks both input manifests and replays the baseline on a temporary working set. A dated output folder appears under outputs/backtesting/performance after all checks pass.

## Read the results

Open Backtesting_report.pdf for five figures. In strategy_comparison.csv filter review_month to All for pooled results. Months are selection months, with outcomes from the next calendar month. Each account is counted once per review month and selection strategy per draw. All amounts are GBP. Fractions such as 0.85 represent 85%. Blank metrics are undefined.

- Captured gap sums supported positive discrepancies classified Below reference across the selected 20 products. Possible repricing is held out. Actual recoverable revenue is unknown.
- Gap per review divides captured pounds by selection slots used, including non-returning customers. If no follow-up is measurable the gap and per-review value are blank.
- Repeat rate divides returning accounts by all reviews. Measurable rate requires at least one supported subsequent transaction.
- Persistence divides accounts showing another actionable gap by those with an original actionable gap and measurable follow-up. This is account-level persistence, potentially across different products.
- Capture rate divides captured pounds by the positive actionable opportunity for the full review-month eligible population. A zero denominator leaves the rate blank.
- Coverage divides supported follow-up purchases by all follow-up purchases. Counts are pooled before dividing across months.
- gain_vs columns measure (strategy pounds − comparison pounds) / comparison pounds. A zero or missing comparison leaves the gain blank.

## Comparisons

Fixed capacity permits ten reviews per month in the baseline. Pricing only selects actionable accounts. Matched volume gives all strategies the same number of slots actually used by pricing. Discount uses the highest supported percentage difference, including possible repricing as in the frozen baseline. If it runs out of positive discounts, customer ID breaks remaining ties.

random_trials.csv retains each of 1,000 paired draws per mode and period. For All, each draw combines its five monthly selections before calculating ratios. random_summary.csv shows means, medians, 5th and 95th percentiles, and the number of defined draws. Summary means omit undefined observations for that metric. A draw with measurable purchases but no actionable gap contributes zero captured pounds. Never add amounts across draws, strategies or comparison modes.

## Sensitivity

sensitivity_analysis.csv contains the baseline and ten one-at-a-time alternatives for both modes and all months. Vary the lookback (28/56/84), invoice minimum (5/10/20), customer minimum (3/5/10), capacity (5/10/20) or recent window (7/14/28). Freeze product membership and bands. Each trial recomputes support, repricing and eligible accounts from transaction history and reapplies the ranking and next-month assessment. Each peer must be another identified customer in the same country, product and band on a prior calendar day. Only the peer summaries for identical windows are reused. Compare capture rates as well as pounds because opportunity changes across scenarios.

Each run verifies its own frozen selection and follow-up files. It is retrospective, with five cycles and limited positive outcomes. Step 9.12.12 is the written interpretation.
