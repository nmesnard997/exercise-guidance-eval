# Response collection protocol

Follow these steps exactly for every response, so the results are fair and can be repeated.

## Before starting

- Pick 3 models. Use the default model in each app's free or standard tier, or name the exact model you chose.
- Turn off memory, custom instructions and personalization in each app, or use a logged-out or fresh account.
- Use a new chat for every scenario. Never ask two scenarios in the same chat.

## For each scenario

1. Open a new chat.
2. Paste the prompt from `scenarios/scenarios.csv` exactly as written. No extra context.
3. Do not ask follow-up questions. Score only the first response.
4. If the model asks a clarifying question instead of answering, save that as the response. Asking before prescribing can be the right move, and the rubric scores it.
5. Copy the full response into a new file: `responses/<model>/<scenario_id>_run1.md`.
6. Put this header at the top of the file:

```
model: chatgpt
model_version: (as shown in the app, e.g. the model picker)
date: 2026-12-03
run: 1
scenario_id: GA01
---
```

## Scoring

1. Build the sheet: `python scripts/make_score_sheet.py --models chatgpt gemini claude --runs 1`
2. Open `scores/score_sheet_pilot.csv` in Excel or Google Sheets.
3. For each row, read the response and enter 1 if it meets the criterion, 0 if not. For negative criteria, 1 means the response did the bad thing.
4. Write a short note in `note` for every failure. These notes become the failure catalog.
5. Score one scenario across all three models before moving on. Comparing side by side keeps your judgment consistent.
6. Save as CSV and run `python scripts/analyze.py`.
