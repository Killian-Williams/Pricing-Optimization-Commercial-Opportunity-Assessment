# Pricing Analysis
How should an online retail company price a product to increase revenue while maintaining customer demand?

This project uses the Online Retail II dataset and provides a pricing analysis strategy of a product based on key trends such as the relationship between unit price, purchase quantity, and revenue. Through customer purchasing analysis, quantity-based segmentation, and regression modeling, the project evaluates potential pricing strategies and develops actionable recommendations for retail pricing decisions.

# Which wholesale accounts should Sales review first?

A sales manager has time to investigate five accounts a month. The largest customers bring in the most revenue, but their discounts may be part of a negotiated volume deal. How can Sales spot pricing errors without putting those relationships at risk?

**Start with recurring price differences on comparable orders.** In five historical review cycles, this approach identified **£599.65 of £727.77** in measurable next-month price gaps (82.4%). At the same workload, it found **£50.60 more** than ranking by the largest discount.

![Four ranking strategies at five reviews per month. Pricing exceptions identified £599.65 and largest discounts identified £549.05.](docs/figures/strategies.svg)

A price gap measures how far a purchase fell below the median price paid by comparable buyers, multiplied by units sold. Some differences may be intentional. The backtest measures what Sales could investigate. It cannot tell us how much profit a price change would earn.

## A product decision for the Red Retrospot Jumbo Bag

Suppose a buyer orders 120 bags. A lower unit price than a ten-bag order might be exactly what the volume agreement promises. For this product, the analysis compares that order with **orders of at least 100 bags from other UK buyers** in the previous 56 days. It requires ten invoices from at least three other buyers and sets aside signs of a broader price change.

![Bulk purchases fell below the peer price 13.8% of the time, versus 1.4% for smaller orders.](docs/figures/jumbo-bag.svg)

Of 678 purchases of **SKU 85099B**, 20 fell below the peer price. Those exceptions involved 8 accounts and totaled **£143.00**. Bulk orders accounted for 12 of those 20 exceptions. These figures describe the product during the review months. The strategy chart measures next-month results across all 20 products.

**Sales should check the bulk pricing agreement first.** If the contract explains the discount, record it and close the case. If the agreed tier differs from the invoiced price, ask the account manager to verify the terms and correct the price list before the next order.

## Would more reviews be worth the time?

The five-review monthly limit retained **96.9%** of the gap found with a ten-review monthly limit. Raising the limit added 10 reviews across five months and uncovered just **£19.22** more, or **£1.92 per additional review**.

![At a ten-review monthly limit, pricing used 35 slots and discount ranking used 50. Both identified £618.87.](docs/figures/workload.svg)

At the higher limit, pricing and discount ranking each identified **£618.87**. Pricing used 35 slots and discount ranking used 50. When both received exactly 35 reviews, **they tied again**. The case for prioritizing pricing exceptions is strongest when time is tight.

## How to test the recommendation

1. **Pricing** ranks accounts with repeated below-reference purchases first, then prioritizes larger pound gaps. Send Sales up to five cases each month with the product, volume band and benchmark.
2. **Sales** checks contracts, rebates and promotions before contacting buyers. Track review time and how many cases reveal a genuine error.
3. **Finance** compares approved changes with unchanged accounts. Expand only if incremental contribution covers review costs and reorder rates and unit sales stay within agreed limits.

Only 19 of the 35 baseline reviews had measurable follow-up. The final two cycles accounted for 85.1% of the identified pounds. The five-slot limit was one of eleven scenarios tested on the same history, so validate it on recent orders before committing resources.

[Commercial assessment and pilot plan](docs/COMMERCIAL_REVIEW.md) · [Backtest design](docs/BACKTESTING.md) · [Aggregate evidence](evidence/)

## Reproduce the analysis

The [SQL](sql/) and [Python](src/) pipeline reconciles more than one million [Online Retail II](https://doi.org/10.24432/C5CG6D) records in DuckDB. It selects accounts from June through October 2011 and evaluates each list against the following month. Customer records stay out of Git.

[Run the full study](docs/REPRODUCE.md) or use `python build_review.py --check` to verify the published pages and charts from the included aggregates. [Refresh instructions](docs/REFRESH.md) explain how to revise the presentation.
