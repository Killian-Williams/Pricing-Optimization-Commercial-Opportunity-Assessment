"""Step 9.12.8-9.12.9. Pool customer-month counts before forming ratios."""
import csv
from collections import defaultdict
from statistics import fmean
import numpy as np

MODES = ("fixed_capacity", "matched_volume")
METHODS = ("pricing", "discount", "revenue", "random")
MONTHS = tuple(f"2011-{i:02}" for i in range(6,11))


def save(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=first.keys())
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def ratio(a,b):
    return a/b if b and a is not None else None


def gain(a,b):
    return ratio(a-b,b) if a is not None and b else None


def counts(records):
    # (purchase count, supported purchases, actionable amount, original positive gap)
    return (len(records), sum(t>0 for t,v,g,h in records),
            sum(v>0 for t,v,g,h in records), sum(t for t,v,g,h in records),
            sum(v for t,v,g,h in records), sum(h and v>0 for t,v,g,h in records),
            sum(h and v>0 and g>0 for t,v,g,h in records),
            round(sum(g for t,v,g,h in records),8))


def pool(rows):
    return tuple(map(sum,zip(*rows)))


def metrics(group, universe):
    n,returned,measured,transactions,valid,at_risk,persist,gap = group
    # A missing follow-up contributes no observed pounds. Do not impute a customer gap.
    opportunity = round(universe[-1],8) if universe[2] else None
    gap = round(gap,8) if measured else None
    return dict(reviews=n, returning=returned, measurable=measured,
                purchases=transactions, supported=valid, persistence_denominator=at_risk,
                persistent=persist, captured_gbp=gap, opportunity_gbp=opportunity,
                gap_per_review_gbp=ratio(gap,n), repeat_rate=ratio(returned,n),
                persistence_rate=ratio(persist,at_risk), capture_rate=ratio(gap,opportunity),
                benchmark_coverage=ratio(valid,transactions), measurable_rate=ratio(measured,n))


def summarize(groups, population, scenario, draws, detail=False):
    universes={m:counts(list(population[m].values())) for m in MONTHS}
    universes["All"]=pool(universes.values())
    comparison, trials, distribution = [], [], []
    for mode in MODES:
        for method in METHODS:
            for i in (range(1,draws+1) if method=="random" else [0]):
                groups[mode,"All",method,i]=pool(groups[mode,m,method,i] for m in MONTHS)
        for m in (*MONTHS,"All"):
            context=dict(scenario=scenario,comparison_mode=mode,review_month=m)
            scores={}
            for method in METHODS:
                if method!="random":
                    scores[method]=metrics(groups[mode,m,method,0],universes[m])
                    continue
                results=[metrics(groups[mode,m,method,i],universes[m]) for i in range(1,draws+1)]
                if detail:
                    trials.extend(dict(**context,iteration=i,**r) for i,r in enumerate(results,1))
                means={}
                for key in results[0]:
                    valid=[r[key] for r in results if r[key] is not None]
                    means[key]=fmean(valid) if valid else None
                    if detail:
                        lo,med,hi=np.percentile(valid,[5,50,95]) if valid else [None]*3
                        distribution.append(dict(**context,metric=key,defined_draws=len(valid),
                            mean=means[key],median=med,p05=lo,p95=hi))
                scores[method]=means
            for method,score in scores.items():
                rec=dict(**context,strategy=method,eligible=universes[m][0],**score)
                for rival in ("random","revenue","discount"):
                    rec["gain_vs_"+rival]=gain(score["captured_gbp"],scores[rival]["captured_gbp"])
                comparison.append(rec)
    return comparison,trials,distribution
