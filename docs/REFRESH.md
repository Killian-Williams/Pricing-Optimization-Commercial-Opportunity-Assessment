# Refresh the commercial assessment

The public build starts at the aggregate reporting stage. It includes a subset of two reports from the frozen Online Retail II run. The original workbook, DuckDB database, customer records, local pipeline modules and simulation draws stay outside this repository. The upstream tests require that local environment.

## Edit the narrative

Use Python 3.10 or later from the repository root. Edit Markdown in templates. Dollar-prefixed names come from the values dictionary in build_review.py. Use two dollar signs for a literal dollar sign.

```powershell
python build_review.py
python build_review.py --check
python -m unittest discover -s tests -p test_review.py
git diff
```

The check compares generated text with the committed pages. Review commercial assumptions after any data change, especially the five-slot pilot, illustrative 25% conversion and three-cycle feasibility period. These are proposed choices.

## Import a verified export

From a local copy with the original analysis available, point the importer at the specific performance directory. Adjust the example path for your machine.

```powershell
$run = "../Pricing Analysis/outputs/backtesting/performance/run_20261221T080614_648644Z"
python build_review.py --run $run
python build_review.py --run $run --check
```

The importer verifies both CSVs against run.json, selects aggregate fields and rebuilds the pages. The hashes in evidence/source.json refer to the full input reports before filtering. The strategy extract retains pooled results for both designs and monthly baseline pricing. The sensitivity extract retains pooled fixed-capacity pricing and discount rows. Monetary fields are GBP.

The renderer pools pounds before dividing, counts account-month slots and checks the comparison behind the recommendation. A different baseline, changed ranking result or incompatible monthly totals require review before publication. Update study-specific checks, dates and wording together when extending the study. Read the diff and commit the templates, aggregates and generated pages together.
