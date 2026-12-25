"""Responsive, self-contained GitHub figures. All bars start at zero."""
from xml.sax.saxutils import escape

NAVY, MUTED, TEAL, BLUE, GOLD, GRAY = (
    "#102f46", "#455f73", "#00776b", "#3266aa", "#af5b12", "#64798d")
METHODS = ("pricing", "discount", "revenue", "random")
LABELS = ("Pricing exceptions", "Largest discount", "Highest revenue", "Random average")
COLORS = (TEAL, BLUE, GOLD, GRAY)


def figure(title, subtitle, headers, rows, limit, note):
    height = 190 + 60 * len(rows)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" '
             f'viewBox="0 0 1000 {height}" role="img" aria-labelledby="title desc">',
             f'<title id="title">{escape(title)}</title>',
             f'<desc id="desc">{escape(subtitle)}. {escape(note)}</desc>',
             '<rect width="100%" height="100%" fill="#f6f9fc" rx="14"/>',
             '<g font-family="Arial, Helvetica, sans-serif">']

    def label(x, y, text, size=20, color=NAVY, weight=400, anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                     f'font-weight="{weight}" fill="{color}">{escape(text)}</text>')

    label(32, 42, title, 28, NAVY, 700)
    label(32, 73, subtitle, 19, MUTED)
    for x, name, align in zip((32, 260, 810, 966), headers, ("start", "start", "end", "end")):
        label(x, 118, name, 16, MUTED, 700, align)
    for i, (name, value, left, right, color) in enumerate(rows):
        y = 157 + 60 * i
        label(32, y+7, name, 20, NAVY, 600)
        for width, fill in [(414, "#e1e9f1"), (414 * float(value / limit), color)]:
            parts.append(f'<rect x="260" y="{y-11}" width="{width:.2f}" height="22" '
                         f'rx="3" fill="{fill}"/>')
        label(810, y+7, left, 21, color, 700, "end")
        label(966, y+7, right, 20, NAVY, 600, "end")
    label(32, height-22, note, 17, MUTED)
    return "\n".join(parts + ["</g>", "</svg>", ""])


def charts(scenarios, baseline, product):
    small = [scenarios["monthly_review_capacity=5", k] for k in METHODS]
    fixed = [baseline["fixed_capacity", "All", k] for k in METHODS]
    total = small[0][6]
    if any(r[0] != 25 or r[6] != total for r in small):
        raise ValueError("Check five-slot scenario")
    strategy = figure(
        "Which accounts should Sales review first?",
        "Five reviews each month across 20 products  ·  25 reviews per strategy",
        ("Selection rule", "Share of all measurable gaps", "Gap found", "Per review"),
        [(name, r[5], f"£{r[5]:,.2f}", f"£{r[5]/r[0]:,.2f}", color)
         for name, r, color in zip(LABELS, small, COLORS)], total,
        f"Full bar = £{total:,.2f} in next-month gaps. Random selection shows the mean of 1,000 draws.")
    bands = product["bands"]
    coverage = []
    for label, band in bands.items():
        n, supported = band["purchases"], band["supported"]
        rate = supported / n
        coverage.append((label + " units", rate, f"{rate:.1%}", f"{supported} of {n}",
                         TEAL if supported else GOLD))
    example = figure(
        "Which hand warmer orders have a reliable comparison?",
        "SKU 22632  ·  UK purchases through May 2011  ·  Each order is compared within its quantity band",
        ("Order size", "Share with a peer benchmark", "Coverage", "Supported"),
        coverage, 1, "Full bar = 100%. Zero coverage means too few comparable purchases to assess the price.")
    efficiency = figure(
        "What did each review slot identify?",
        "Up to ten reviews per month  ·  Includes selected accounts with no follow-up purchase",
        ("Selection rule", "Average gap per review", "Per review", "Slots used"),
        [(name, r[5]/r[0], f"£{r[5]/r[0]:,.2f}", f"{r[0]:.0f} of 50", color)
         for name, r, color in zip(LABELS, fixed, COLORS)], 20,
        "Scale runs from £0 to £20. Pricing stops when eligible exceptions run out. Random results are averages.")
    return {f"docs/figures/{name}.svg": svg for name, svg in
            [("strategies", strategy), ("hand-warmer", example), ("workload", efficiency)]}
