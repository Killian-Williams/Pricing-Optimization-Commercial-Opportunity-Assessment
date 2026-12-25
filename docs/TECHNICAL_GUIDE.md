# Pricing Analysis

Follow the [reproduction guide](REPRODUCE.md) for the full build and the [commercial review](COMMERCIAL_REVIEW.md) for the decision. The commands below run individual checks after setup.

## Run from the project root in PowerShell

Close competing SQLTools sessions before running the pipeline.

```powershell
.\.venv\Scripts\python.exe main.py --pipeline
```

This checks the database and refreshes audit files, v3 coverage and five monthly exception CSVs.
Add --rebuild to reimport data/online_retail_II.xlsx and validate inside a transaction.
Run main.py without flags for the fast read-only checks. Test the code and saved exports separately with

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_pricing_engine
.\.venv\Scripts\python.exe -m src.verify
.\.venv\Scripts\python.exe visualize.py 85123A
```

## Read the results

- outputs/exceptions/2011-MM.csv contains one row per UK invoice and selected stock code.
  Positive historical_gap means the actual price was lower. The ratio price_gap_pct is a fraction.
  Preserve blank financials. These are historical comparisons and do not establish recoverable revenue.
- outputs/audit includes reconciliation, the ranked screen, profile evidence, parity checks and monthly controls.
  The before file reconstructs the previous SQL grouping. SQL 03 corrects same-day splits.
- outputs/segmentation/band_validation_v3.csv is current. The pipeline uses SQL 07 with temporary tables and SQL 08 to verify the exports.
- The full workbook contains overlapping annual sheets. Keep all raw rows and prefer the newer
  sheet for repeated invoices only after checking that every removed line has a matching counterpart.
  Aggregate included lines by invoice, product, customer, country and day, retaining the earliest time.
  The uniqueness check prevents silent splits if customer, market or day conflict.

## Frozen analytical choices, 20 December 2026

config/selected_products.csv holds the first 20 eligible products by the pre-June screen.
Units were inferred from historical descriptions. Spotty and Retrospot bag wording and spacing
variants were treated as the same unit. Count cake cases in packs of 72, and tin sets as sets.
No selected code showed a conflicting pack size. 22632 remains a separate four-band regression product.
The persistent CandidateBands table is historical pilot data. config/ProductBands.csv is authoritative.

The trial splits were reviewed against ordering multiples and same-month median prices through May 2011.
See outputs/segmentation/segmentation_decisions.csv and band_validation_v3.csv. Larger quantities are
kept separate even with sparse support. Some bulk bands have no supported calibration purchases.
The review reflects an analytical choice from this dataset, without commercial approval.

The repricing check rounds the median difference to six decimal places.
The prior 56 calendar days exclude the target day and buyer. The most recent 14 days are compared
with the preceding 42. A missing period retains an otherwise supported benchmark. Price differences
use 12 decimal places to remove binary floating-point residue. No materiality threshold is assumed.

The workbook controls, frozen dates, independent verification SQL and regression expectations are
specific to this version. Reruns replace current reports only after validation. Archive a version
before changing the selection, bands or benchmark rules.
