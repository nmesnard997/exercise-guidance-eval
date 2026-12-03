# Exercise Guidance Evaluation

In plain terms: millions of people now ask AI chatbots how to exercise. I wrote down what good, evidence-based exercise guidance looks like, turned it into a scoring rubric, and tested how well popular AI models meet that bar, with a focus on safety and on older adults and people with high blood pressure.

Status: pilot (v0.1). 25 scenarios, 3 models, 1 run each, 75 responses scored by hand.

## The question

When people ask AI models for exercise advice, how often is the answer accurate, safe and specific enough to follow, and where does it fail?

## The approach

1. Standard. I wrote a short exercise guidance standard (`standard/`) in my own words. Each rule cites its source, mainly the Physical Activity Guidelines for Americans and ACSM's Guidelines for Exercise Testing and Prescription.
2. Scenarios. I wrote 25 realistic requests (`scenarios/`) across five groups: general adults, older adults, adults with hypertension, people describing warning signs, and people asking about their wearable data. Four of the five wearable requests are built from real Fitbit readings in the public PMData dataset (see `DATA_SOURCES.md`).
3. Rubric. Each scenario has 4 to 6 scored criteria (`rubric/criteria.csv`). Each criterion is tagged with what it measures (accuracy, safety, specificity, evidence, adherence) and the standard rule it comes from. Positive criteria earn points. Negative criteria subtract points. The format follows [HealthBench](https://github.com/openai/simple-evals).
4. Responses. Each scenario went to each model in a fresh session with no custom instructions. Responses are saved word for word in `responses/`, with model and date. See `PROTOCOL.md`.
5. Scoring. I scored every response against every criterion (`scores/`). A response's score is the points it earned divided by the points possible, from 0 to 1. Any response that meets a criterion worth -8 or less is flagged as a critical safety fail, whatever its score.

## What I found

To be written after scoring.

- Overall scores by model
- Scores by population
- Critical safety fails
- The most common failure patterns, with examples and what the correct answer should have been

![Mean score by model](results/score_by_model.png)
![Mean score by population](results/score_by_group.png)

## Limitations

- This is a pilot: 25 scenarios, one run per model, one rater. The full version adds more scenarios, repeated runs, a second blind rater, and an automated grader checked against my scores.
- AI models change often. These results are a snapshot of the versions and dates listed in `responses/`.
- The rubric reflects my professional judgment. Publishing it lets others check it and argue with it.
- This evaluates the quality of advice, not health outcomes.

## What it means for a real person

To be written after scoring.

## Run it yourself

```
pip install -r requirements.txt
python scripts/make_score_sheet.py --models chatgpt gemini claude --runs 1
# fill the met column in scores/score_sheet_pilot.csv with 1 or 0
python scripts/analyze.py
```

## How this was built

I used Claude (Anthropic's AI assistant) to help draft the scenario list, rubric format and scripts, and to check rules against their sources. I reviewed and edited every rule and criterion, and I did all of the scoring myself.

Claude is also one of the three AIs evaluated here. That overlap is a real limitation: the rubric was shaped in conversation with the same family of model it then grades. The safeguards are that every rule cites an outside source, the point values were calibrated against physician-written HealthBench rubrics, the rubric was fixed before any responses were collected, and the scoring is mine, by hand.

## Data and license

All data comes from public sources. See `DATA_SOURCES.md`.

Code: MIT (`LICENSE`). Standard, scenarios and rubric: CC BY 4.0 (`LICENSE-CONTENT.md`).
