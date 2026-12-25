# How much review capacity is worth using?

[Portfolio overview](../README.md) · [Metric definitions](BACKTESTING.md) · [Source record](../evidence/source.json)

## Decision for the commercial lead

**Approve a five-account monthly pilot in shadow mode.** Keep current terms in place while Sales verifies the exceptions. Finance should establish review costs and contribution margins before anyone contacts a customer about a price change.

Five slots per month identified **£599.65 across 25 reviews**, retaining 96.9% of the baseline pricing queue’s £618.87. At this tighter cap, pricing identified £50.60 more than the discount rule. This was one of eleven scenarios examined on the same history. Treat the choice of five as a hypothesis for new data.

Moving from five to ten available slots added 10 reviews and £19.22 of observed gap, or **£1.92 per additional review**. Doubling the cap again to twenty made no difference. Investigate the highest priorities first and leave unused slots open.

## What the pounds represent

For a supported purchase below the peer reference, the price difference times units gives a historical gap. The next-month total across eligible accounts was £727.77. The baseline pricing queue identified £618.87 and missed £108.90. A negotiated rebate, service agreement or clearance price could explain the entire difference on an account.

| Monthly limit | Ranking | Reviews | Gap identified | Share of gap | Gap per review |
|---|---|---:|---:|---:|---:|
| Up to 10 | Pricing | 35 | £618.87 | 85.0% | £17.68 |
| Up to 10 | Discount | 50 | £618.87 | 85.0% | £12.38 |
| Up to 10 | Revenue | 50 | £566.75 | 77.9% | £11.34 |
| Up to 10 | Random mean | 50 | £10.79 | 1.5% | £0.22 |
| Equal volume | Pricing | 35 | £618.87 | 85.0% | £17.68 |
| Equal volume | Discount | 35 | £618.87 | 85.0% | £17.68 |
| Equal volume | Revenue | 35 | £550.75 | 75.7% | £15.74 |
| Equal volume | Random mean | 35 | £9.03 | 1.2% | £0.26 |

The first comparison allows ten reviews per month. Pricing stops when actionable cases run out. The second gives every rule the same monthly count. Discount ranking ties pricing under both designs. It can also include possible repricing. Revenue ranking prioritizes account size regardless of price evidence. Random rows show averages over 1,000 draws. Each row is an alternative use of the same capacity.

## How reliable is the result?

Of 35 account-month reviews, 23 involved a return purchase within the follow-up window and 19 reviews had supported purchases. Among 19 measurable reviews with an initial gap, 13 showed another gap, potentially on a different product. An account can appear in several months. Missing follow-up leaves the outcome uncertain.

| Selection month | Reviews | Measurable | Identified | Eligible gap | Capture |
|---|---:|---:|---:|---:|---:|
| 2011-06 | 7 | 4 | £29.20 | £48.20 | 60.6% |
| 2011-07 | 6 | 2 | £34.60 | £41.00 | 84.4% |
| 2011-08 | 5 | 4 | £28.50 | £60.90 | 46.8% |
| 2011-09 | 8 | 5 | £192.13 | £224.03 | 85.8% |
| 2011-10 | 9 | 4 | £334.44 | £353.64 | 94.6% |

The final two selections contributed 85.1% of identified pounds. A large late order can dominate a pooled rate. Five cycles cannot establish seasonality or predict current customer behavior. Recheck on recent transactions and report the largest account’s share before scaling.

<details>
<summary>How the eleven pricing scenarios changed the result</summary>

| Single change | Reviews | Identified | Eligible gap | Capture |
|---|---:|---:|---:|---:|
| Baseline | 35 | £618.87 | £727.77 | 85.0% |
| lookback days = 28 | 35 | £257.19 | £366.09 | 70.3% |
| lookback days = 84 | 35 | £540.47 | £825.77 | 65.5% |
| minimum invoices = 5 | 38 | £922.47 | £1,062.17 | 86.8% |
| minimum invoices = 20 | 33 | £257.19 | £366.09 | 70.3% |
| minimum customers = 5 | 35 | £618.87 | £727.77 | 85.0% |
| minimum customers = 10 | 33 | £299.19 | £408.09 | 73.3% |
| monthly review capacity = 5 | 25 | £599.65 | £727.77 | 82.4% |
| monthly review capacity = 20 | 35 | £618.87 | £727.77 | 85.0% |
| recent days = 7 | 36 | £613.87 | £722.77 | 84.9% |
| recent days = 28 | 35 | £635.97 | £744.87 | 85.4% |

Relaxing the invoice minimum admits additional comparisons and changes the eligible gap. A higher pound total alone cannot establish that the weaker benchmark is better. Keep the original support rules during the pilot so the team can isolate the effect of queue size.

</details>

## What would make a review pay?

At five slots the historical gap averaged £23.99 per review. If a quarter translated into incremental contribution before review costs, the team could spend **£6.00 per review** to break even. This illustrative assumption has no observed conversion rate behind it. If all differences reflected valid terms, the review would earn nothing and still cost staff time.

Use actual net selling prices, units and variable costs to compare contribution against a control group. Subtract incremental review and implementation costs once. Include sales lost to churn or lower order volume in the contribution comparison. Do not book the historical gap as revenue.

## Proposed pilot and decision rules

| Stage | Owner | Action and decision |
|---|---|---|
| Before launch | Finance and Sales Operations | Measure loaded hourly cost, minutes per review, margins and historical reorder rates. Agree acceptable declines in units and retention before testing. |
| First three monthly cycles | Pricing analyst | Freeze both top-five lists before follow-up. Review the pricing list and track overlap with discount ranking. Record support, repeat gaps, analyst time and reasons for exclusions. |
| Case review | Account manager | Check pack size, contract, rebates, promotions and price-list changes. Close justified differences, refer broad shifts to category management and hold weak comparisons. Escalate only unexplained recurring gaps for approval. |
| Controlled test | Sales lead and Finance | If verified opportunities exceed review costs, size a prospective test using observed margin variation. Randomly assign eligible accounts to approved changes or unchanged terms. Keep repeat accounts in the same group. |
| Scale or stop | Commercial lead | Compare net contribution per assigned account, units and reorder rate over a full reorder window. Pause on a guardrail breach. Expand only if the lower confidence bound for incremental net contribution exceeds zero and both guardrails hold. Extend observation if inconclusive. |

Three monthly lists are a feasibility check. They cannot establish a causal margin effect. If discount ranking produces equivalent verified value at lower operating cost, retain that simpler process.
