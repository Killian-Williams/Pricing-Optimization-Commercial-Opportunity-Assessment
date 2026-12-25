r"""Step 9.12.6. Freeze the verified June-October 2011 selection preview.
Run: .\.venv\Scripts\python.exe freeze_selections.py
Check: .\.venv\Scripts\python.exe freeze_selections.py --verify
"""
import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parent
BASE = Path("outputs/backtesting")
PREVIEW = BASE / "step_9_12_5_preview"
FROZEN = ROOT / BASE / "frozen"
FILES = {
    PREVIEW / "selections_preview.csv": "customer_selections.csv",
    PREVIEW / "counts.csv": "counts.csv",
    PREVIEW / "first_draw.csv": "first_draw.csv",
    BASE / "eligible_customers.csv": "eligible_customers.csv",
    Path("config/settings.yaml"): "config/settings.yaml",
    Path("config/ProductBands.csv"): "config/ProductBands.csv",
    Path("config/selected_products.csv"): "config/selected_products.csv",
    Path("src/backtesting.py"): "src/backtesting.py",
    Path("run_backtesting.py"): "run_backtesting.py",
    Path("sql/09_backtesting.sql"): "sql/09_backtesting.sql",
    Path("freeze_selections.py"): "freeze_selections.py",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def controls(folder):
    totals = Counter()
    months = Counter()
    with (folder / "customer_selections.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            totals[row["strategy"]] += 1
            if row["strategy"] == "pricing" and row["comparison_mode"] == "fixed_capacity":
                months[row["review_month"]] += 1
    require(totals == {"pricing":70, "discount":85, "revenue":85, "random":85000},
            f"Unexpected Step 9.12.5 strategy counts: {totals}")
    require(months == {f"2011-{m:02}":n for m,n in enumerate([7,6,5,8,9],6)},
            f"Unexpected Step 9.11 selections: {months}")
    return {"selection_rows":sum(totals.values()), "rows_by_strategy":dict(totals),
            "pricing_accounts_per_month":dict(months)}


def verify(folder):
    manifest = folder / "manifest.json"
    expected = (folder / "manifest.sha256").read_text().strip()
    require(digest(manifest) == expected, "Manifest changed")
    meta = json.loads(manifest.read_text(encoding="utf8"))
    require(set(meta["sha256"]) == set(FILES.values()), "Unexpected manifest file list")
    for name, checksum in meta["sha256"].items():
        require(digest(folder / name) == checksum, f"Changed or missing file: {name}")
    require(controls(folder) == meta["controls"], "Snapshot counts changed")
    print("PASS: 85,240 selection rows. All snapshot checksums match.")
    print("Manifest SHA-256:", expected)


def freeze():
    import yaml
    FROZEN.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    name = now.strftime("baseline_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:8]
    destination = FROZEN / name
    require(not destination.exists(), "Snapshot already exists")
    with tempfile.TemporaryDirectory(dir=FROZEN) as tmp:
        snapshot = Path(tmp) / "snapshot"
        for source, name_in_snapshot in FILES.items():
            target = snapshot / name_in_snapshot
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / source, target)
        cfg = yaml.safe_load((snapshot / "config/settings.yaml").read_text(encoding="utf-8-sig"))["validation"]
        require((cfg["monthly_review_capacity"],cfg["random_seed"],
                 cfg["first_review_month"],cfg["last_review_month"]) ==
                (10,22632,"2011-06","2011-10"), "Settings differ from the verified baseline")
        report = controls(snapshot)
        # Reproduce the previews in isolation, without any evaluation-month sales files.
        replay = Path(tmp) / "replay"
        for source in ("run_backtesting.py","src/backtesting.py","config/settings.yaml",
                       "outputs/backtesting/eligible_customers.csv"):
            target = replay / source
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(snapshot / FILES[Path(source)],target)
        (replay / "src/__init__.py").touch()
        subprocess.run([sys.executable,"-B","run_backtesting.py"], cwd=replay,
                       check=True, stdout=subprocess.DEVNULL)
        for source, target in FILES.items():
            if source.parent == PREVIEW:
                require(digest(replay/source) == digest(snapshot/target),
                        f"{source.name} differs from replay. Inspect the preview before freezing.")
        checksums = {target:digest(snapshot/target) for target in FILES.values()}
        for source, target in FILES.items():
            require(digest(ROOT/source)==checksums[target], f"Input changed during freeze: {source}")
        meta = {"id":destination.name,"created_utc":now.isoformat(),
                "python":sys.version,"settings":cfg,"iterations_per_month":1000,
                "controls":report,"preview_replay":"byte-identical","sha256":checksums}
        manifest = snapshot / "manifest.json"
        manifest.write_text(json.dumps(meta,indent=2,sort_keys=True),encoding="utf8")
        (snapshot/"manifest.sha256").write_text(digest(manifest)+"\n",encoding="ascii")
        verify(snapshot)
        snapshot.rename(destination)
    print("Frozen folder:",destination)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", nargs="?", const="latest", metavar="BASELINE_ID")
    args = parser.parse_args()
    if args.verify is None:
        freeze()
    else:
        snapshots = sorted(p for p in FROZEN.glob("baseline_*") if p.is_dir())
        require(bool(snapshots), "No frozen baseline found")
        folder = snapshots[-1] if args.verify=="latest" else FROZEN/args.verify
        require(folder in snapshots, "Unknown baseline ID")
        print("Checking",folder)
        verify(folder)
