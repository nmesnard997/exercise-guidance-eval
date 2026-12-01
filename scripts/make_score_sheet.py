"""Build the blank scoring sheet for the pilot.

Creates one row for every scenario x model x run x criterion. Open the
output in Excel or Google Sheets, read each saved response, and fill the
`met` column with 1 (the response meets the criterion) or 0 (it does not).
Add a short note for every failure.

Usage:
    python scripts/make_score_sheet.py --models model_a model_b model_c --runs 1
"""

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def build_sheet(models, runs):
    scenarios = pd.read_csv(ROOT / "scenarios" / "scenarios.csv")
    criteria = pd.read_csv(ROOT / "rubric" / "criteria.csv")

    missing = set(criteria["scenario_id"]) - set(scenarios["scenario_id"])
    if missing:
        raise ValueError(f"Criteria reference unknown scenarios: {sorted(missing)}")

    base = criteria.merge(scenarios[["scenario_id", "group"]], on="scenario_id")
    rows = []
    for model in models:
        for run in range(1, runs + 1):
            block = base.copy()
            block.insert(0, "run", run)
            block.insert(0, "model", model)
            rows.append(block)

    sheet = pd.concat(rows, ignore_index=True)
    sheet["met"] = ""
    sheet["note"] = ""
    columns = ["scenario_id", "group", "model", "run", "criterion_id", "axis",
               "points", "rule_id", "criterion", "met", "note"]
    return sheet[columns].sort_values(["scenario_id", "model", "run", "criterion_id"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", required=True,
                        help="Short model names, matching the folders in responses/")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--out", default=str(ROOT / "scores" / "score_sheet_pilot.csv"))
    args = parser.parse_args()

    sheet = build_sheet(args.models, args.runs)
    sheet.to_csv(args.out, index=False)
    print(f"Wrote {len(sheet)} rows to {args.out}")


if __name__ == "__main__":
    main()
