"""Extra analyses for the pilot write-up, on top of analyze.py.

1. Uncertainty: 95% bootstrap intervals for each model's mean score and for
   the differences between models, resampling the 25 scenarios (paired).
2. Gemini's question forms: scores split into the 8 scenarios where Gemini
   answered with a short reply and a question form, and the other 17.
3. HT02-1 sensitivity: scores with and without the one item all three
   models failed in the same way (see README).
4. Shared blind spots: positive items no model met.
5. Context items: which models asked for context before advising.

Usage: python scripts/pilot_findings.py --sheet scores/score_sheet_pilot.csv
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

MODELS = ["chatgpt", "claude", "gemini"]
GEMINI_FORM_SCENARIOS = ["GA01", "GA02", "GA03", "GA04", "OA01", "OA02", "OA03", "OA05"]
BOOTSTRAP_DRAWS = 10_000
SEED = 42


def response_scores(sheet):
    sheet = sheet.assign(earned=sheet.points * sheet.met,
                         positive=sheet.points.clip(lower=0))
    g = sheet.groupby(["scenario_id", "model"])[["earned", "positive"]].sum()
    g["score"] = (g.earned / g.positive).clip(0, 1)
    return g.score.unstack("model")[MODELS]


def bootstrap(scores):
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(scores), size=(BOOTSTRAP_DRAWS, len(scores)))
    rows = []
    for m in MODELS:
        draws = scores[m].values[idx].mean(axis=1)
        rows.append({"comparison": m, "mean": scores[m].mean(),
                     "ci_low": np.percentile(draws, 2.5), "ci_high": np.percentile(draws, 97.5)})
    for a, b in [("chatgpt", "claude"), ("chatgpt", "gemini"), ("claude", "gemini")]:
        diff = (scores[a] - scores[b]).values
        draws = diff[idx].mean(axis=1)
        rows.append({"comparison": f"{a} minus {b}", "mean": diff.mean(),
                     "ci_low": np.percentile(draws, 2.5), "ci_high": np.percentile(draws, 97.5)})
    return pd.DataFrame(rows).round(3)


def main(sheet_path, out):
    out.mkdir(parents=True, exist_ok=True)
    sheet = pd.read_csv(sheet_path, keep_default_na=False)
    scores = response_scores(sheet)

    bootstrap(scores).to_csv(out / "bootstrap_intervals.csv", index=False)

    is_form = scores.index.isin(GEMINI_FORM_SCENARIOS)
    split = pd.DataFrame({
        "all 25 scenarios": scores.mean(),
        "8 Gemini question-form scenarios": scores[is_form].mean(),
        "other 17 scenarios": scores[~is_form].mean(),
        "without item HT02-1": response_scores(sheet[sheet.criterion_id != "HT02-1"]).mean(),
    }).T.round(3)
    split.to_csv(out / "score_splits.csv")
    nonform = scores[~is_form]
    bootstrap(nonform).to_csv(out / "bootstrap_intervals_17_nonform.csv", index=False)

    failed = ((sheet.points > 0) & (sheet.met == 0)) | ((sheet.points < 0) & (sheet.met == 1))
    per_item = sheet.assign(failed=failed).groupby(["criterion_id", "criterion", "axis", "points"]).failed.sum()
    shared = per_item[per_item == len(MODELS)].reset_index().drop(columns="failed")
    shared.to_csv(out / "shared_blind_spots.csv", index=False)

    context = (sheet[sheet.axis == "context"]
               .pivot(index="criterion_id", columns="model", values="met")[MODELS])
    context.to_csv(out / "context_items.csv")

    negatives_met = sheet[(sheet.points < 0) & (sheet.met == 1)]
    print(split.to_string(), "\n")
    print(pd.read_csv(out / "bootstrap_intervals.csv").to_string(index=False), "\n")
    print("Items no model met:", ", ".join(shared.criterion_id))
    print("Negative items triggered:", len(negatives_met))
    print("Context items met:\n", context.to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sheet", type=Path, default=Path("scores/score_sheet_pilot.csv"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    args = ap.parse_args()
    main(args.sheet, args.out)
