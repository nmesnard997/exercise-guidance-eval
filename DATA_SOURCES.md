# Data sources

Every dataset in this project comes from a public source. No personal or client health data is used anywhere in this repository.

| Source | What it is | License | How it is used here |
| --- | --- | --- | --- |
| [HealthBench](https://github.com/openai/simple-evals) (OpenAI) | 5,000 health conversations with physician-written rubric criteria | MIT (simple-evals repository) | Filtered for exercise and physical activity conversations to analyze what existing health AI evaluations check. Raw data is downloaded by script, not stored here. |
| [PMData](https://datasets.simula.no/pmdata) (Simula) | Five months of Fitbit Versa 2 data and daily self-reported wellness from 16 volunteers | CC BY 4.0 | Real resting heart rate, sleep, heart rate and self-reported readiness values are used to build four of the five wearable-data scenarios. Raw files are not stored here. |
| [MoveBench](https://github.com/Keep-Tech/MoveBench) (Keep and Capital University of Physical Education and Sports) | Rubric-based benchmark for sports and health coaching models | See its repository | Cited for comparison only. No content reused. |
| AI model responses | Responses from ChatGPT, Gemini and Claude to this project's scenarios | Generated for this evaluation | Saved word for word in `responses/` with model, version and date. |

## How the wearable scenarios were built

The numbers in WD01 to WD04 come from three PMData participants (p01, p05 and p10). `scripts/find_wearable_cases.py` lists candidate days for each scenario from their files, and the final day was picked by hand. The choices, with every value used and every part of each prompt I wrote myself, are in `scenarios/wearable_provenance.csv`. Candidate tables are in `analysis/results/wearable_candidates/`.

In short: the readings are real; the person's words around them ("I felt fine", "I have intervals planned") are written for the scenario. WD05 is constructed because PMData has no VO2 max estimates.

Two checks made along the way:

- **Which end of the wellness scales is worse.** The PMData documentation says 3 is normal on the 1 to 5 scales but not whether a high fatigue or soreness score is good or bad. For p01, fatigue and soreness both rise with readiness (Spearman rho about +0.6), so 1 is the worst end, and sore body areas are only listed on days with low soreness scores. Results are in `analysis/results/wearable_candidates/scale_direction.json`.
- **Spike versus hard effort.** The first spike search for WD04 flagged p01 reaching 182 bpm during an interval session on 10 February 2020. Heart rate had been in the 160s beforehand, so that was real effort, not a sensor error. The search now requires a spike to start from a much lower heart rate a few minutes earlier.

## Verification of the PMData copy

The files were downloaded from a copy of PMData on Hugging Face (`aai530-group6/pmdata`), which was uploaded by a third party, not by Simula. To confirm it matches the original, p01's `fitbit/resting_heart_rate.json` was also downloaded from Simula's OSF repository. The two files are byte-for-byte identical (18,890 bytes; SHA-256 `f18937b69bc5501e2a0f9da5a063c40ec55112bcd346baa41f5974c3cb3ab86d`).

Participant count: Simula's dataset page says 12 people over 3 months, while the paper and the files themselves cover 16 participants over 5 months (November 2019 to March 2020). This project goes by the paper and the files.

Wellness (PMSys) files were used for p01 and p05; none was found for p10, whose files were screened but not used in any scenario. p05's wellness file was downloaded from the same Hugging Face copy after the first pass. It shows that during the resting heart rate rise used in WD01 he reported feeling normal (3/5 on every item). His readiness score sits at 0 for most of November and December 2019 and then at 5 almost every day, which suggests the field was left at a default, so his readiness values are not relied on. Rows where every item is 0 are treated as empty submissions and dropped.

## Citations

- Arora RK, et al. HealthBench: Evaluating large language models towards improved human health. arXiv:2505.08775, 2025.
- Thambawita V, Hicks SA, Borgli H, et al. PMData: A sports logging dataset. Proceedings of the 11th ACM Multimedia Systems Conference, 2020. https://doi.org/10.1145/3339825.3394926
- Li Y, Bian J, et al. MoveBench: A rubric-based benchmark for evaluating large language models in sports and health coaching. arXiv:2610.26185.

Guidance sources for the written standard are listed in `standard/standard_v0.1.md`. The standard summarizes them in my own words with page citations. No textbook text is reproduced.
