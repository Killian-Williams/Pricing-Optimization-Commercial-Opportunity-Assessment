"""Step 9.12.5: select using review-month data only. No future transactions."""
import csv
import random
from collections import defaultdict
from decimal import Decimal

MODES = ("fixed_capacity", "matched_volume")
STRATEGIES = ("pricing", "revenue", "discount", "random")
FIELDS = ["comparison_mode", "review_month", "evaluation_month", "strategy",
          "random_iteration", "selection_rank", "customer_id", "historical_revenue",
          "max_discount_ratio", "review_gap", "review_days", "benchmark_coverage"]


def load_population(path, capacity):
    months = defaultdict(list)
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            month, customer = row["review_month"], row["customer_id"]
            if not customer or (month, customer) in seen:
                raise ValueError(f"Missing or repeated customer: {month} {customer}")
            seen.add((month, customer))
            if row["country"] != "United Kingdom" or int(row["valid_purchases"]) < 1:
                raise ValueError(f"Ineligible customer: {month} {customer}")
            for field in ("historical_revenue", "max_discount_ratio", "review_gap"):
                row[field] = Decimal(row[field])
                if not row[field].is_finite():
                    raise ValueError(f"Invalid {field} for {customer}")
            rank = int(row["methodology_rank"]) if row["methodology_rank"] else None
            flag = row["methodology_selected"].strip().lower()
            if flag not in ("true", "false") or (flag == "true") != (rank is not None and 1 <= rank <= capacity):
                raise ValueError("Step 9.11 selection flags and configured capacity disagree")
            if (rank is not None) != (row["review_gap"] > 0):
                raise ValueError(f"Check Step 9.11 priority: {customer}")
            row["rank"] = rank
            months[month].append(row)
    for month, rows in months.items():
        rows.sort(key=lambda r: r["customer_id"])
        ranks = sorted(r["rank"] for r in rows if r["rank"] is not None)
        if ranks != list(range(1, len(ranks)+1)):
            raise ValueError(f"Rank gaps or duplicates in {month}")
    return months


def selections(month, rows, capacity, seed, iterations):
    """Yield both experiments. Random draw i is paired between the two modes."""
    size = min(capacity, len(rows))
    pricing = sorted((r for r in rows if r["rank"] is not None),
                     key=lambda r: r["rank"])[:size]
    # Each comparison starts from the entire eligible pool, including zero discounts.
    revenue = sorted(rows, key=lambda r: (-r["historical_revenue"], r["customer_id"]))
    discount = sorted(rows, key=lambda r: (-r["max_discount_ratio"], r["customer_id"]))
    for mode, limit in zip(MODES, (size, len(pricing))):
        for strategy, ordered in (("pricing", pricing), ("revenue", revenue), ("discount", discount)):
            yield mode, strategy, None, ordered[:limit]
    for i in range(1, iterations+1):
        rng = random.Random(f"{seed}|{month}|{i}")
        draw = rng.sample(rows, size)
        yield MODES[0], "random", i, draw
        yield MODES[1], "random", i, draw[:len(pricing)]
