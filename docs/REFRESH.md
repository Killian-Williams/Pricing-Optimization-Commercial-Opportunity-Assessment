# Refresh the commercial assessment

The [complete pipeline](REPRODUCE.md) produces local reports. The lightweight reporting build uses two aggregate CSV extracts and one product summary and does not require the workbook.

## Edit the narrative

Use Python 3.10 or later from the repository root. Edit Markdown in templates. Dollar-prefixed names come from the values dictionary in build_review.py. Use two dollar signs for a literal dollar sign.

```powershell
python build_review.py
python build_review.py --check
python -m unittest discover -s tests -p test_review.py
git diff
```

The check compares generated text with the committed pages. Review commercial assumptions after any data change, especially the five-slot pilot, illustrative 25% conversion and three-cycle feasibility period. These are proposed choices.

## Refresh the hand warmer pilot and figures

Run `python product_case.py` after rebuilding the calibration tables. It reads the four coverage rows for SKU 22632 from `outputs/segmentation/band_validation_v3.csv` and aggregates units and sales from the local `band_peer_detail_v3.csv` for the same purchases. The price and quantity summaries must reconcile. Keep the detail file private. Compare its output with [the pilot summary](../evidence/hand_warmer.json). Review changes in coverage, unit prices or scope before replacing that file. The full pipeline checks this summary separately because the backtest excludes the pilot. Importing a performance run leaves it untouched.

The chart generator in `review_figures.py` reads aggregate values through `build_review.py`. The same build and check commands cover the five SVGs in `docs/figures/`. Commit them alongside the updated pages.

## Import a verified export

From a local copy with the original analysis available, point the importer at the specific performance directory. Adjust the example path for your machine.

```powershell
$run = (Get-ChildItem outputs/backtesting/performance -Directory -Filter run_* | Sort-Object Name -Descending | Select-Object -First 1).FullName
python build_review.py --run $run
python build_review.py --run $run --check
```

The importer verifies both source CSVs against run.json, selects aggregate fields and rebuilds the pages. The hashes in evidence/source.json refer to the full input reports before filtering. The strategy extract retains pooled results for both designs and monthly baseline pricing. The sensitivity extract retains pooled fixed-capacity pricing and discount rows plus revenue and random selection at the five-review limit. Monetary fields are GBP.

The renderer pools pounds before dividing, counts account-month slots and checks the comparison behind the recommendation. A changed ranking result or incompatible monthly totals require review before publication. Update study-specific checks, dates and wording together when extending the study. Read the diff and commit the templates, aggregates and generated pages together.
