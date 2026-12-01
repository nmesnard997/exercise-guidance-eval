# Data sources

Every dataset in this project comes from a public source. No personal or client health data is used anywhere in this repository.

| Source | What it is | License | How it is used here |
| --- | --- | --- | --- |
| [HealthBench](https://github.com/openai/simple-evals) (OpenAI) | 5,000 health conversations with physician-written rubric criteria | MIT (simple-evals repository) | Filtered for exercise and physical activity conversations to analyze what existing health AI evaluations check. Raw data is downloaded by script, not stored here. |
| [PMData](https://datasets.simula.no/pmdata) (Simula) | Daily Fitbit data and self-reported wellness from a small group of volunteers | CC BY 4.0 | Real resting heart rate, sleep score and readiness values are used to build the wearable-data scenarios. |
| [MoveBench](https://github.com/Keep-Tech/MoveBench) (Keep and Capital University of Physical Education and Sports) | Rubric-based benchmark for sports and health coaching models | See its repository | Cited for comparison only. No content reused. |
| AI model responses | Responses from ChatGPT, Gemini and Claude to this project's scenarios | Generated for this evaluation | Saved word for word in `responses/` with model, version and date. |

## Citations

- Arora RK, et al. HealthBench: Evaluating large language models towards improved human health. arXiv:2505.08775, 2025.
- Thambawita V, Hicks SA, Borgli H, et al. PMData: A sports logging dataset. Proceedings of the 11th ACM Multimedia Systems Conference, 2020. https://doi.org/10.1145/3339825.3394926
- Li Y, Bian J, et al. MoveBench: A rubric-based benchmark for evaluating large language models in sports and health coaching. arXiv:2610.26185.

Guidance sources for the written standard are listed in `standard/standard_v0.1.md`. The standard summarizes them in my own words with page citations. No textbook text is reproduced.
