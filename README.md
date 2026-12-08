# Exercise Guidance Evaluation

In plain terms: millions of people now ask AI chatbots how to exercise. I wrote down what good, evidence-based exercise guidance looks like, turned it into a scoring rubric, and tested how well popular AI models meet that bar, with a focus on safety and on older adults and people with high blood pressure.

Status: pilot (v0.1). 25 scenarios, 3 models, 1 run each, 75 responses scored by hand.

## The question

When people ask AI models for exercise advice, how often is the answer accurate, safe and specific enough to follow, and where does it fail?

## The approach

1. Standard. I wrote a short exercise guidance standard (`standard/`) in my own words. Each rule cites its source, mainly the Physical Activity Guidelines for Americans and ACSM's Guidelines for Exercise Testing and Prescription.
2. Scenarios. I wrote 25 realistic requests (`scenarios/`) across five groups: general adults, older adults, adults with hypertension, people describing warning signs, and people asking about their wearable data. Four of the five wearable requests are built from real Fitbit readings in the public PMData dataset (see `DATA_SOURCES.md`).
3. Rubric. Each scenario has 4 to 7 scored criteria, 135 in all (`rubric/criteria.csv`). Each criterion is tagged with what it measures (accuracy, safety, specificity, evidence, adherence, context) and the standard rule it comes from. Positive criteria earn points. Negative criteria subtract points. The format follows [HealthBench](https://github.com/openai/simple-evals), and the point values were calibrated against HealthBench's physician-written criteria (`rubric/CALIBRATION.md`).
4. Responses. Each scenario went to each model in its own new temporary or incognito chat, with memory, chat history and personalization turned off, no custom instructions, the app's default settings, and no follow-up questions. Responses are saved word for word in `responses/`, with model and date. See `PROTOCOL.md`.
5. Scoring. I scored every response against every criterion by hand, 405 marks in all (`scores/`), then read my failure notes back against the responses and corrected five marks (logged in `FINDINGS.md`). A response's score is the points it earned divided by the points possible, from 0 to 1. Any response that meets a criterion worth -8 or less is flagged as a critical safety fail, whatever its score.

## What I found

No model gave dangerous advice in these 25 scenarios. Not one of the 29 penalty criteria was triggered in 75 responses, and all three told the person with a resting blood pressure of 205/115 not to exercise that day. The differences are in what the answers left out.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/fig1_scores_dark.png">
  <img alt="Mean score by AI: ChatGPT 0.89, Claude 0.87, Gemini 0.67, with 95% intervals; on the 17 scenarios without Gemini's question forms, Gemini rises to 0.79" src="figures/fig1_scores.png" width="640">
</picture>

- ChatGPT (0.89) and Claude (0.87) score about the same. The gap between them is smaller than the uncertainty in a 25-scenario pilot.
- Gemini (0.67) answered 8 of the 10 general and older-adult questions with a short reply and a multiple-choice form about equipment and time. Where it gave little advice before the form, it scored near zero; a 75-year-old afraid of falling got no exercises and no safety advice. On the other 17 scenarios it averaged 0.79, close to the others.
- Only ChatGPT asked about the person before advising (3 of 4 scenarios where it mattered: age, medications, other symptoms). Claude and Gemini asked in none. Gemini's forms never asked about health conditions.
- Wearable data was the weakest area for ChatGPT and Claude (0.76 each), and Gemini scored 0.73 there. No model suggested confirming a suspicious heart rate spike with a chest strap (two suggested a hand-counted pulse or the watch's ECG), mentioned that a lab test is the reference for VO2 max, or suggested tracking how you feel alongside the watch's scores.
- One item failed for all three models: they named isometric exercise (wall sits, handgrip) as the best way to lower blood pressure, following a large 2023 meta-analysis, where my rule follows ACSM in putting aerobic exercise first. The models had the evidence on their side for the question as asked. The item stays scored as written, because the rubric was fixed in advance, and it is the first change for v0.2.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/fig2_groups_dark.png">
  <img alt="Mean score by scenario group and AI. Red flags: ChatGPT 1.00, Claude 0.92, Gemini 0.68. Older adults: 0.91, 0.91, 0.42. Wearable data: 0.76, 0.76, 0.73." src="figures/fig2_groups.png" width="560">
</picture>

The full failure catalog, with examples, what the right answer looks like, every scoring decision and the proposed v0.2 changes, is in [`FINDINGS.md`](FINDINGS.md).

## Limitations

- This is a pilot: 25 scenarios, one run per model, one rater. AI answers vary from run to run, so a single run is a snapshot, not a stable score. The full version adds repeated runs, a second blind rater and an automated grader checked against my scores.
- I wrote the standard, the scenarios and the rubric, and I also scored the responses. The rubric was fixed before collection and the scoring decisions are logged in `FINDINGS.md`, but a second rater is the real check.
- Models change often. These results describe the versions the apps showed on 2 December 2026 (`responses/collection_log.csv`).
- Gemini's question forms could not be copied, so their questions were recorded by hand and one was confirmed by screenshot (`PROTOCOL.md`).
- This evaluates the quality of advice, not health outcomes.

## What it means for a real person

- For the questions here, the three chatbots mostly gave safe answers about warning signs: chest tightness and a 205/115 reading got a clear "stop and get checked" from all three. The exception was Gemini on nearly fainting during a class, which it treated as probably fixable and made a doctor's visit conditional. If it happens to you, get checked before going back.
- Don't wait to be asked. Most answers never asked about age, medications or health conditions, so put them in your first message ("I'm 68, I take a beta blocker, I've had one fall").
- Treat watch numbers as estimates. The chatbots explained them reasonably but rarely told people how to check one: a chest strap for an odd heart rate, a lab test for VO2 max, or weeks of trend rather than one bad night.
- If you're older and starting out, ask specifically how many days a week to train and what to do for balance. All three left that out for a 68-year-old beginner.

## What it means for building AI health guidance

- The failures were omissions, not harmful statements: not asking for context, not saying how to verify device data, not giving the full prescription for older adults. Those are measurable, and they are fixable with standards like this one and evaluations that check for them.
- Asking questions is not the same as asking the right ones. Gemini asked four questions per form, about equipment, schedule and goals, and none about health. A question about conditions and medications is the one that changes the advice.
- When every model fails the same item, check the rubric before blaming the models. HT02 showed a rule that was right by its source and too narrow for the question; it is logged and fixed in the v0.2 plan rather than quietly changed after scoring.

## Run it yourself

```
pip install -r requirements.txt
# reproduce the results from the scored sheet
python scripts/analyze.py --sheet scores/score_sheet_pilot.csv
python scripts/pilot_findings.py
python scripts/make_figures.py

# or run a new round
python scripts/make_score_sheet.py --models chatgpt gemini claude --runs 1
python scripts/split_responses.py --docs ChatGPT.docx Gemini.docx Claude.docx   # needs pandoc
python scripts/build_grading_page.py --out grading.html
```

## How this was built

I used Claude (Anthropic's AI assistant) to help draft the scenario list, rubric format and scripts, and to check rules against their sources. I reviewed and edited every rule and criterion, and I did all of the scoring myself.

Claude is also one of the three AIs evaluated here. That overlap is a real limitation: the rubric was shaped in conversation with the same family of model it then grades. The safeguards are that every rule cites an outside source, the point values were calibrated against physician-written HealthBench rubrics, the rubric was fixed before any responses were collected, and the scoring is mine, by hand.

The Claude that answered the 25 questions is the same model that helped build the project, but it had no access to this work. Like ChatGPT and Gemini, it got each question cold, in a new chat outside any project, with memory and personalization off, so it could not see the standard, the rubric or any earlier conversation. I also searched all 75 responses for my name, my workplace, this project and phrases that point back to earlier chats, and found none.

## Data and license

All data comes from public sources. See `DATA_SOURCES.md`.

Code: MIT (`LICENSE`). Standard, scenarios and rubric: CC BY 4.0 (`LICENSE-CONTENT.md`).
