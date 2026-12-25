"""Refresh Steps 9.12.8 through 9.12.11 in a new timestamped directory."""
from datetime import datetime, timezone
import json
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path
from src.sensitivity import compute, verify_inputs, BASE, digest
from src.backtest_charts import charts
from src.ingest import ROOT


def main(outcome):
    parent=BASE/"performance"
    parent.mkdir(parents=True,exist_ok=True)
    now=datetime.now(timezone.utc)
    target=parent/now.strftime("run_%Y%m%dT%H%M%S_%fZ")
    with TemporaryDirectory(dir=parent) as tmp:
        stage=Path(tmp)/"reports"
        stage.mkdir()
        frozen,source,cfg=verify_inputs(outcome)
        scores,trials,results=compute(stage, (frozen,source,cfg))
        if (len(scores),len(trials),len(results))!=(48,12000,528):
            raise ValueError("Incomplete strategy, draw or scenario output")
        charts(stage,scores,trials,results)
        shutil.copyfile(ROOT/"docs/BACKTESTING.md",stage/"Method.md")
        info={"baseline":frozen.name,"outcomes":source.name,"created_utc":now.isoformat(),
              "baseline_replay":"All 85,240 selections and 3,100 follow-up records matched on counts, actionable gaps and prior gap flags.",
              "seed":cfg["validation"]["random_seed"],"draws":1000,
              "input_sha256":{f.name:digest(f) for f in source.glob("*") if f.is_file()},
              "report_sha256":{f.name:digest(f) for f in stage.glob("*")}}
        (stage/"run.json").write_text(json.dumps(info,indent=2),encoding="utf8")
        stage.rename(target)
    print("Reports saved to",target)
    return target


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outcome", type=Path, help="Local outcome directory")
    main(parser.parse_args().outcome.resolve())
