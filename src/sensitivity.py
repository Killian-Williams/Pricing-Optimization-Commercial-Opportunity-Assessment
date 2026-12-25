"""Step 9.12.10. Rebuild transaction evidence and re-rank before looking up outcomes."""
import csv
import hashlib
import json
from collections import defaultdict
from decimal import Decimal
from itertools import zip_longest
import duckdb
import yaml

from src.ingest import ROOT, DB
from src.backtesting import selections
from src.benchmarking import repricing_note
from src.exceptions import amounts, classify
from src.segmentation import load_bands
from src.performance import counts, MONTHS, summarize, save

BASE=ROOT/"outputs/backtesting"
OPTIONS={"lookback_days":[28,84], "minimum_invoices":[5,20],
         "minimum_customers":[5,10], "monthly_review_capacity":[5,20], "recent_days":[7,28]}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def records(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        yield from csv.DictReader(stream)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_inputs(outcome):
    meta=json.loads((outcome/"run.json").read_text())
    frozen=BASE/"frozen"/meta["baseline"]
    manifest=frozen/"manifest.json"
    require(digest(manifest)==meta["manifest_sha256"]==(frozen/"manifest.sha256").read_text().strip(),"Baseline changed")
    info=json.loads(manifest.read_text())
    for name,sha in info["sha256"].items():
        require(digest(frozen/name)==sha, f"Snapshot changed: {name}")
    for m,sha in meta["evaluation_sha256"].items():
        require(digest(ROOT/"outputs/exceptions"/(m+".csv"))==sha, f"Evaluation changed: {m}")
    cfg=yaml.safe_load((frozen/"config/settings.yaml").read_text(encoding="utf-8-sig"))
    require(info["iterations_per_month"]==1000 and cfg["validation"]["random_seed"]==22632,"Wrong experiment")
    return frozen,outcome,cfg


def read_baseline(frozen,outcome):
    # Verify every outcome against the frozen input and count each selection once.
    population=defaultdict(dict)
    order=defaultdict(list)
    for src,r in zip_longest(records(frozen/"eligible_customers.csv"),records(outcome/"eligible_outcomes.csv")):
        require(src and r and all(r[k]==v for k,v in src.items()), "Eligible rows changed")
        m,c=r["review_month"],r["customer_id"]
        n,v=int(r["future_purchases"]),int(r["future_valid_purchases"])
        require(bool(r["future_financial_gap"])==(v>0) and n>=v>=0,"Invalid support")
        population[m][c]=(n,v,float(r["future_financial_gap"] or 0),float(r["review_gap"])>0)
    require(sum(map(len,population.values()))==3100,"Missing population")
    for src,r in zip_longest(records(frozen/"customer_selections.csv"),records(outcome/"customer_outcomes.csv")):
        require(src and r and all(r[k]==v for k,v in src.items()), "Selection changed")
        m,c=r["review_month"],r["customer_id"]
        val=(int(r["future_purchases"]),int(r["future_valid_purchases"]),
             float(r["future_financial_gap"] or 0),float(r["review_gap"])>0)
        require(val==population[m][c] and bool(r["future_financial_gap"])==(val[1]>0),"Inconsistent follow-up")
        order[r["comparison_mode"],m,r["strategy"],int(r["random_iteration"] or 0)].append(c)
    require(len(order)==10030 and sum(map(len,order.values()))==85240,"Missing selection rows")
    groups={k:counts([population[k[1]][c] for c in ids]) for k,ids in order.items()}
    return population,order,groups


def customers(peers,params):
    buyers=defaultdict(lambda:defaultdict(lambda:dict(
        purchases=0,valid=0,historical_revenue=Decimal(0),review_gap=Decimal(0),
        max_discount_ratio=None,dates=set(),below=0,rank=None)))
    for invoice,code,customer,day,qty,price,revenue,n,breadth,med,old,new in peers:
        month=day.isoformat()[:7]
        a=buyers[month][str(customer)]
        a["purchases"]+=1
        a["historical_revenue"]+=revenue
        if n<params["minimum_invoices"] or breadth<params["minimum_customers"]:
            continue
        a["valid"]+=1
        unit,discount,_,positive=amounts(med,price,qty)
        if a["max_discount_ratio"] is None or discount>a["max_discount_ratio"]:
            a["max_discount_ratio"]=discount
        if classify(unit,repricing_note(med,old,new))=="Below reference":
            a["dates"].add(day)
            a["below"]+=1
            a["review_gap"]+=positive
    return buyers


def priority(a):
    days=len(a["dates"])
    return (-(days>=2),-a["review_gap"],-days,-a["below"]/a["valid"],
            -a["valid"]/a["purchases"],-a["valid"],a["customer_id"])


def simulate(buyers,params,seed,draws,reference=None):
    population,groups={},{}
    for m in MONTHS:
        next_month=f"2011-{int(m[-2:])+1:02}"
        pool=[]
        for customer,a in sorted(buyers[m].items()):
            if a["valid"]:
                pool.append(dict(a,customer_id=customer))
        ranked=sorted((r for r in pool if r["review_gap"]>0),key=priority)
        for rank,r in enumerate(ranked,1):
            r["rank"]=rank
        # No follow-up field is exposed to the selection engine.
        choices=selections(m,pool,params["monthly_review_capacity"],seed,draws)
        pop=population[m]={}
        for r in pool:
            c=r["customer_id"]
            follow=buyers[next_month].get(c)
            pop[c]=(follow["purchases"] if follow else 0,follow["valid"] if follow else 0,
                    float(follow["review_gap"]) if follow else 0.,r["review_gap"]>0)
        if reference:
            require(pop==reference[0][m], f"Rebuilt population/outcomes differ for {m}")
        for mode,strategy,i,chosen in choices:
            key=(mode,m,strategy,i or 0)
            ids=[r["customer_id"] for r in chosen]
            if reference:
                require(ids==reference[1][key], f"Frozen ranking mismatch {key}")
            require(len(set(ids))==len(ids)<=params["monthly_review_capacity"],"Invalid selections")
            groups[key]=counts([pop[c] for c in ids])
    return population,groups


def scenarios(base):
    yield "Baseline",base
    for field,values in OPTIONS.items():
        for value in values:
            yield f"{field}={value}",dict(base,**{field:value})


def compute(out, inputs):
    frozen,outcome,cfg=inputs
    seed=cfg["validation"]["random_seed"]
    base=dict(cfg["benchmark"],monthly_review_capacity=cfg["validation"]["monthly_review_capacity"])
    population,order,groups=read_baseline(frozen,outcome)
    scores,trials,dist=summarize(groups,population,"Baseline",1000,True)
    save(out/"strategy_comparison.csv",scores)
    save(out/"random_trials.csv",trials)
    save(out/"random_summary.csv",dist)
    codes={r["stockcode"] for r in records(frozen/"config/selected_products.csv")}
    bands=load_bands(frozen/"config/ProductBands.csv")
    sql=(ROOT/"sql/10_sensitivity_peers.sql").read_text(encoding="utf-8-sig")
    results=[]
    with duckdb.connect(str(DB),read_only=True) as con:
        con.execute("SET threads=3")
        con.execute("CREATE TEMP TABLE bands(stockcode VARCHAR,lo INTEGER,hi INTEGER,bandname VARCHAR)")
        con.executemany("INSERT INTO bands VALUES (?,?,?,?)",
                        [(s,*b) for s in sorted(codes) for b in bands[s]])
        cache={}
        for label,params in scenarios(base):
            print("Checking",label,flush=True)
            window=params["lookback_days"],params["recent_days"]
            if window not in cache:
                cache[window]=con.execute(sql,dict(lookback=window[0],recent=window[1])).fetchall()
                require(len(cache[window])==10167,"Unexpected June-November transaction count")
            buyers=customers(cache[window],params)
            pop,selected=simulate(buyers,params,seed,1000,(population,order) if label=="Baseline" else None)
            if label=="Baseline":
                require(all(groups[k]==v for k,v in selected.items()),"Baseline metrics differ")
                rows=scores
            else:
                rows=summarize(selected,pop,label,1000)[0]
            results.extend(dict(**r,**params) for r in rows)
    save(out/"sensitivity_analysis.csv",results)
    return scores,trials,results
