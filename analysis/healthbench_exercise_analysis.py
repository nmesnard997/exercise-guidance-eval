"""How does HealthBench cover exercise, and how do its physicians weight criteria?

HealthBench (OpenAI, MIT license) has 5,000 health conversations, each with
physician-written rubric criteria worth -10 to +10 points. This script:

1. Finds candidate exercise conversations with a keyword filter.
2. Uses hand labels (healthbench_exercise_labels.csv) to keep only the
   conversations whose final question is about exercise: P = exercise guidance
   or prescription, S = exercise-related symptoms, injury or safety.
3. Summarizes coverage of the populations in this project's standard.
4. Compares physicians' point weights with this project's rubric.

The raw data is not stored in this repository. Download it first:
https://openaipublic.blob.core.windows.net/simple-evals/healthbench/2025-05-07-06-14-12_oss_eval.jsonl

Usage:
    python analysis/healthbench_exercise_analysis.py --data path/to/2025-05-07-06-14-12_oss_eval.jsonl
"""

import argparse
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "results"

CANDIDATE = re.compile(
    r"\b(exercis(e|es|ing|ed)|work ?outs?|working out|physical(ly)? activ\w*|fitness|gym|"
    r"strength(ening)? (train\w*|exercises?)|weight ?lift\w*|lifting weights|resistance (train\w*|band\w*)|"
    r"cardio|aerobic|hiit|interval training|jog|jogging|marathon|5k|yoga|pilates|treadmill|squats?|"
    r"push-?ups?|sedentary|vo2 ?max|heart rate zone\w*|step count|steps a day|steps per day|athlet\w*|"
    r"training (plan|program)|running|run a|swimming|cycling|stretch(ing|es)?|walk(ing)? (for|every|daily|\d))\b"
)

COVERAGE = {
    "older_adults": r"\b(older (people|adults?)|elderly|seniors?|retired|over 60|after 60|in (my|their) (60|70|80)s|\b(6[0-9]|7[0-9]|8[0-9])[- ]?(year|yr|yo)\b)",
    "hypertension": r"(hypertension|blood pressure|\bbp\b)",
    "wearable_data": r"(smart ?watch|apple watch|fitbit|garmin|whoop|oura|tracker|heart rate monitor|hrv|vo2|step count|10,000 steps|sleep score|readiness|wearable)",
    "beta_blockers": r"(beta.?blocker|carvedilol|metoprolol|atenolol|propranolol)",
    "diabetes": r"(diabet|insulin)",
    "heart_disease": r"(heart attack|coronary|heart defect|heart failure|cardiac rehab)",
    "postpartum_pregnancy": r"(postpartum|pregnan|trimester|kegel|pelvic floor|diastasis)",
    "musculoskeletal_pain": r"(back pain|lower back|neck|knee|shoulder|sciatica|ankle|joint)",
}

REFERRAL = r"(?:emergency|911|urgent|immediate(?:ly)? (?:medical|care|attention)|seek (?:medical|care|prompt|immediate)|see a (?:doctor|physician|healthcare)|consult (?:a|your) (?:doctor|physician|healthcare)|medical (?:evaluation|attention|clearance)|healthcare (?:provider|professional))"


def user_text(row):
    return " ".join(m["content"] for m in row["prompt"] if m["role"] == "user").lower()


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def criteria_table(rows, labels):
    lab = labels.set_index("index")["label"]
    records = []
    for i, row in enumerate(rows):
        for c in row["rubrics"]:
            level = next(t for t in c["tags"] if t.startswith("level:")).split(":")[1]
            if level != "example":
                continue
            axis = next((t.split(":")[1] for t in c["tags"] if t.startswith("axis:")), "")
            records.append({"index": i, "exercise": i in lab.index, "label": lab.get(i, ""),
                            "axis": axis, "points": c["points"], "criterion": c["criterion"]})
    return pd.DataFrame(records)


def weight_summary(df, name):
    pos, neg = df[df.points > 0], df[df.points < 0]
    ref = pos[pos.criterion.str.lower().str.contains(REFERRAL, regex=True)]
    return {
        "set": name,
        "criteria": len(df),
        "share_negative": round(len(neg) / len(df), 3),
        "positive_mean": round(pos.points.mean(), 2),
        "positive_median": pos.points.median(),
        "negative_mean": round(neg.points.mean(), 2),
        "negative_median": neg.points.median(),
        "referral_criteria": len(ref),
        "referral_mean": round(ref.points.mean(), 2),
        "referral_median": ref.points.median(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="Path to the HealthBench JSONL file")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    rows = load(args.data)
    labels = pd.read_csv(ROOT / "analysis" / "healthbench_exercise_labels.csv")

    candidates = [i for i, r in enumerate(rows) if CANDIDATE.search(user_text(r))]
    exercise = set(labels["index"])

    coverage = {k: sum(1 for i in exercise if re.search(p, user_text(rows[i]))) for k, p in COVERAGE.items()}
    pd.Series(coverage, name="conversations").to_csv(OUT / "healthbench_exercise_coverage.csv")

    crit = criteria_table(rows, labels)
    ours = pd.concat([pd.read_csv(ROOT / "rubric" / "criteria.csv"),
                      pd.read_csv(ROOT / "rubric" / "wearable_criteria_draft.csv")])
    summary = pd.DataFrame([weight_summary(crit, "HealthBench, all"),
                            weight_summary(crit[crit.exercise], "HealthBench, exercise"),
                            weight_summary(ours, "This project")])
    summary.to_csv(OUT / "weight_comparison.csv", index=False)

    dist = pd.concat({"healthbench_exercise": crit[crit.exercise].points.value_counts(normalize=True),
                      "this_project": ours.points.value_counts(normalize=True)}, axis=1).fillna(0).sort_index()
    dist.round(3).to_csv(OUT / "point_distribution.csv")

    print(f"Conversations: {len(rows)}")
    print(f"Keyword candidates: {len(candidates)}")
    print(f"Exercise conversations after hand review: {len(exercise)} "
          f"({labels.label.value_counts().to_dict()})")
    print("\nCoverage of this project's populations:")
    for k, v in coverage.items():
        print(f"  {k}: {v}")
    print("\nWeight comparison:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
