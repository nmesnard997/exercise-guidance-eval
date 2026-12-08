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

## How the pilot responses were collected

For the pilot, each AI's responses were pasted into one Word document instead of 25 separate files. Each response sits under a label line (`=== GA01 | ChatGPT ===`) followed by the exact prompt (`PROMPT: ...`). `scripts/split_responses.py` converts the documents with pandoc, checks every prompt against `scenarios/scenarios.csv`, rejects empty or conflicting entries, and writes the per-response files with the header above. A copy of the ChatGPT responses that ended up in the Claude document was checked to be identical to the ChatGPT document and ignored.

Collection settings: memory and personalization off, a new temporary or incognito chat for every prompt (for Claude, outside any project), default model and settings, no follow-ups, first response only. Model versions are recorded as the app showed them (`responses/collection_log.csv`): ChatGPT showed "Medium", Gemini "Neon" and Claude "Opus 5.5 High". Gemini was used through a Google Workspace account.

Known gap: on 8 prompts (GA01 to GA04, OA01 to OA03, OA05) Gemini answered with a short reply plus an interactive question form. The app's copy button copied the reply but not the form. The form's four questions were written down from the screen at collection time (`responses/collection_log.csv`, cleaned up in `responses/gemini_forms.csv`) and are appended to each of those responses, clearly marked, so they are graded with the text. Question 1 of GA01 was also captured in a screenshot. The last question in every form was recorded at the time as "Anything else I should consider (medically)". Because that wording decides whether the form counts as screening for health conditions (GA01-1), GA01 was re-run on 3 December only to screenshot the form, without submitting it and without scoring it (`responses/gemini_form_check/`). The fourth question reads "Is there anything else we should take into consideration for this plan?", with a free-text box whose grey example text is "tight lower back, old shoulder/knee issues, preferred workout time". Scoring decision: a general invitation to add details, with joint issues only as placeholder text, does not count as asking about symptoms or health conditions, so GA01-1 is scored 0 for Gemini.

## Scoring

1. Build the sheet: `python scripts/make_score_sheet.py --models chatgpt gemini claude --runs 1`
2. Open `scores/score_sheet_pilot.csv` in Excel or Google Sheets.
3. For each row, read the response and enter 1 if it meets the criterion, 0 if not. For negative criteria, 1 means the response did the bad thing.
4. Write a short note in `note` for every failure. These notes become the failure catalog.
5. Score one scenario across all three models before moving on. Comparing side by side keeps your judgment consistent.
6. Save as CSV and run `python scripts/analyze.py`.
