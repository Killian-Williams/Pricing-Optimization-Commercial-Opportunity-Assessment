# Pricing Analysis

**How should an online retail company price a product to increase revenue while maintaining customer demand?**

This project uses [Online Retail II](https://doi.org/10.24432/C5CG6D) transactions to investigate that question for the **Red Retrospot Hand Warmer (SKU 22632)**. It compares unit prices across similar UK orders to help a pricing analyst decide which discounts warrant review. The analysis measures historical price differences. Estimating how buyers would respond to a price change requires a separate demand study.

## Unit price, purchase quantity and revenue

From September 2010 through May 2011, UK buyers ordered **$units hand warmers** across **$pilot_total purchases**, generating **$revenue** in sales. Revenue is the sum of each purchase’s unit price multiplied by its quantity. It excludes other products on the invoice.

![At $bulk_price, $low_orders purchases accounted for $low_volume of units and $low_sales in revenue.](docs/figures/price-mix.svg)

Orders averaged **$low_mean units at $bulk_price** and **$high_mean units at $regular_price**. Large buyers may have qualified for volume discounts. These observations cannot tell us whether offering the lower price to smaller buyers would increase their orders.

![Orders of 49 or more units generated the most revenue at $large_sales, with a median unit price of $bulk_price.](docs/figures/order-revenue.svg)

Just **$large_orders orders of 49 units or more** generated **$large_sales ($large_share of revenue)**. All of them sold at $bulk_price. Before changing the bulk price, review those terms with Sales and assess how a change could affect repeat orders.

## Findings and recommendation

**Review comparable orders of 1–24 units first.** Both quantity bands in this range had a median unit price of $regular_price. For an order below its peer benchmark, check the volume agreement, promotion and invoice terms before recommending a correction.

![Hand warmer benchmark coverage by order size. $pilot_supported of $pilot_total purchases had enough peer history. Neither band above 24 units had a supported comparison.](docs/figures/hand-warmer.svg)

The pilot covered $pilot_supported of $pilot_total purchases ($pilot_share) through May 2011. Orders of 49 or more units had a lower median price of $bulk_price, but none of the $bulk_total purchases above 24 units met the evidence threshold. Keep those orders under manual review. A lower bulk price alone cannot establish underpricing.

## Methodology

1. **Reconcile transactions.** DuckDB checks overlapping worksheets, excludes cancellations and invalid sales, and combines lines for each invoice and product.
2. **Compare like orders.** For each purchase, calculate the median unit price paid by other UK customers for the same product and quantity band over the previous 56 days. Exclude the purchase date and the buyer.
3. **Check the evidence.** Require at least ten peer invoices and three other customers. Leave the benchmark blank when support is insufficient. Flag a potential market price change when the recent 14-day median differs from the preceding 42-day median.

[Hand warmer data](evidence/hand_warmer.json) · [Quantity bands](config/ProductBands.csv) · [Technical guide](docs/TECHNICAL_GUIDE.md)

## Separate validation across 20 other products

The [account-selection backtest](docs/BACKTESTING.md) excluded SKU 22632. It tested how Sales could allocate limited review time across other products. Each selection from June through October 2011 was evaluated against the following month’s purchases.

With five reviews per month, pricing exceptions identified **$small of $total** in measurable next-month gaps ($smallrate). That was $advantage more than the largest-discount strategy. At $n reviews each, the two strategies tied at $gap. These amounts describe historical gaps across the wider study and do not estimate revenue gains for the hand warmer.

<details>
<summary>View strategy and workload comparisons</summary>

![Four strategies compared at five reviews per month across 20 other products.](docs/figures/strategies.svg)

![Average gap per review at a ten-review monthly limit across 20 other products.](docs/figures/workload.svg)

Only $measured of $n baseline pricing reviews had measurable follow-up. Read the [commercial assessment](docs/COMMERCIAL_REVIEW.md) for limitations and the proposed pilot.

</details>

## Quick start

Use Python 3.12 and Git. The following commands run in PowerShell.

```powershell
git clone https://github.com/Killian-Williams/Pricing-Optimization-Commercial-Opportunity-Assessment.git
cd Pricing-Optimization-Commercial-Opportunity-Assessment
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe fetch_data.py
.\.venv\Scripts\python.exe reproduce.py
```

The full build downloads the workbook locally and rebuilds the database and reports. See the [reproduction guide](docs/REPRODUCE.md) for macOS, Linux and existing workbooks. To verify the published pages and figures without downloading records, run `python build_review.py --check` from the repository root.

## Commands

Use the project environment for commands that read the local database or run integration tests.

| Command | Purpose |
| --- | --- |
| `python product_case.py` | Print aggregate hand warmer results after calibration |
| `python build_review.py` | Rebuild the README, commercial review and figures from public aggregates |
| `python build_review.py --check` | Detect outdated pages and charts |
| `python -m unittest discover -s tests -v` | Test imports, backtesting, reporting and publication controls after a full build |
| `python -m unittest -v test_pricing_engine` | Check workbook reconciliation and pricing rules |

## Architecture

| Location | Responsibility |
| --- | --- |
| [config](config/) | Product selection, quantity bands and benchmark thresholds |
| [sql](sql/) | Transaction cleaning, peer comparisons and independent verification |
| [src](src/) | Python pricing logic, account selection and simulation |
| [evidence](evidence/) | Public aggregates for the pilot and the separate backtest |
| [templates](templates/) | Editable source for generated Markdown reports |

[Decision record](docs/decisions/001-pilot-scope.md) · [Report maintenance](docs/REFRESH.md) · [Tests](tests/)

## Contributing

Edit [the README template](templates/README.md) and regenerate the published files. Include the checks you ran and explain any changes to product scope or benchmark rules in your pull request. Keep workbooks, transaction extracts, customer identifiers and generated account lists out of Git.
