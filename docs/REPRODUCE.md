# Reproduce the Online Retail II study

Use Python 3.12 in a fresh checkout. Run one build at a time from the repository root. Close any other connections to the local DuckDB database. The rebuild replaces the local analysis tables, working exports and exception files. It keeps dated snapshots and performance reports.

## Install and run

In PowerShell, use the virtual environment directly.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe fetch_data.py
.\.venv\Scripts\python.exe reproduce.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m unittest -v test_pricing_engine
```

On macOS or Linux, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` for the remaining commands.

The download step retrieves [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) directly from UCI. Alternatively, extract the original workbook into `data/online_retail_II.xlsx` and run the same commands. The fetch script checks the existing file against the study checksum and leaves it in place. Use the original two-sheet workbook without resaving it.

Source credit goes to Daqing Chen (2012), [Online Retail II](https://doi.org/10.24432/C5CG6D), UCI Machine Learning Repository, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The study reconciles duplicate worksheet entries, filters purchases and publishes derived aggregates.

## What runs

| Stage | Code | Local result |
|---|---|---|
| Import and reconcile | main.py, src/ingest.py, src/validation.py, SQL 00–03 | 1,067,371 source rows and 992,190 invoice-product purchases |
| Screen and benchmark | src/pipeline.py, src/benchmarking.py, src/exceptions.py, SQL 04, 07 and 08 | Product and quantity-band checks, then independently verified June–October exceptions |
| Select accounts | review_queue.py, SQL 05 and 09, run_backtesting.py, freeze_selections.py | 3,100 eligible account-months and 85,240 selection rows including random draws. Replay verifies the selection snapshot before follow-up |
| Measure outcomes | generate_november.py, evaluate_customers.py | July–November follow-up linked to the frozen selections |
| Compare strategies | run_performance.py, src/sensitivity.py, src/performance.py, SQL 10 | 48 strategy rows, 12,000 random trial summaries and 528 sensitivity rows |
| Verify publication | build_review.py and reproduce.py | The product summary, two aggregate CSV extracts, two Markdown pages and three charts must match the checkout |

Open the newest `outputs/backtesting/performance/run_*/Backtesting_report.pdf` for the charts. Full reports have different timestamps, snapshot IDs and file hashes on each run. The comparison excludes run metadata. A mismatch stops the build and leaves the published evidence unchanged. See [report maintenance](REFRESH.md) for deliberate updates.

## Keep records local

The workbook contains transaction and customer identifiers. Keep the checkout in a private location. The workbook, database, temporary extracts, account queues, exception files and frozen selections are ignored by Git. Ignore rules do not prevent manual uploads, force-adds or cloud sync. Avoid sharing local logs and output folders. Review staged files with `git diff --cached` before publishing changes.

For a quick check without downloading records or installing dependencies, run `python build_review.py --check`. The complete integration tests above require the local rebuild.
