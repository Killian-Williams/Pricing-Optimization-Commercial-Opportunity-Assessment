# Which retail accounts deserve a pricing review?

**Online Retail II · UK wholesale pricing · SQL, DuckDB and Python**

A sales manager has time to investigate only a few accounts each month. Should the team start with the biggest customers, the deepest discounts, or purchases below a comparable peer price?

**Recommendation — test five reviews per month before changing prices.** Across five historical cycles, that smaller queue identified $small of the $total measurable next-month gap ($smallrate). Expanding to ten available slots added $delta across $extra additional reviews. The commercial case depends on how much survives contract checks, review costs and customer response.

[Read the commercial assessment and pilot plan](docs/COMMERCIAL_REVIEW.md) · [Inspect the aggregate results](evidence/) · [Review the backtest design](docs/BACKTESTING.md)

## What the baseline showed

| Selection rule | Reviews used | Next-month gap identified |
|---|---:|---:|
| Pricing exceptions | $n | $gap |
| Largest discounts, full capacity | $slots | $gap |
| Largest discounts, equal workload | $n | $gap |

Pricing identified **$rate** of the measurable gap with **$fewer fewer reviews** than a filled queue. Discount ranking tied at equal workload. The strongest reason to pilot the pricing rule is that it gives account managers a specific peer comparison to investigate. The study measured discrepancies only. It cannot establish how much additional profit a price change would produce.

## How the analysis worked

1. Reconcile overlapping annual sheets across more than one million transaction rows. Screen 20 products using history before June 2011 and separate purchases by quantity band.
2. Compare each purchase with other UK customers buying the same product in the same band over the prior 56 days. Require ten invoices and three peer customers. Set aside possible market repricing.
3. Select accounts using information available in June through October 2011. Evaluate the following month, compare four selection rules and run 1,000 random draws per cycle plus eleven sensitivity scenarios.

Only $measured of $n pricing reviews had measurable follow-up. September and October selections accounted for $share of the identified pounds. This concentration makes a yearly projection unreliable.

## Reproduce or revise the report

[Rebuild the complete SQL and Python pipeline](docs/REPRODUCE.md) with Python 3.12. Download the [UCI source workbook](https://doi.org/10.24432/C5CG6D) locally with `python fetch_data.py`, then run `python reproduce.py` after installing [dependencies](requirements.txt). The build checks the published numbers against a fresh run. Customer records and detailed outputs stay out of Git.

To check the two published pages from aggregate data alone, run `python build_review.py --check`. This quick check needs no third-party packages. See the [technical guide](docs/TECHNICAL_GUIDE.md), [tests](tests/) and [refresh instructions](docs/REFRESH.md) for details.
