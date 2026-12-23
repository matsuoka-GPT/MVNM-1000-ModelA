# MVNM-1000 Model A — Economic Simulation Framework

[Zenodo v1.0.0](https://doi.org/10.5281/zenodo.25584199) · [Concept DOI](https://doi.org/10.5281/zenodo.25584198) · [Visual Report](https://matsuoka-gpt.github.io/mvnm/)

Author and final responsibility for research and release — Takafumi Matsuoka, Matsuoka-GPT Thought Experiment Lab. GPT, Gemini and Codex assisted with research, development and verification. GPT reviewed this release preparation. Gemini did not participate in this release review.
[日本語](README.md) · Public version 1.0.0

A baseline virtual economy for comparative policy experiments grounded in 2015 Japanese statistics and institutions. Developed for research on economic security by a human lead and multiple AI collaborators. Other research, replication and modification are welcome. No endorsement of the originating framework is required.

1,000 people in 450 households interact across seven industries and eight institutional sectors. Monthly production, credit, payment and balance-sheet changes are reconciled through stock-flow consistent double-entry accounting.

All 1,260 archived seed-months (five seeds × 252 months) had zero yen SFC residuals. After the pre-release reporting fix, seed 42 was rerun and seeds 43–46 were reclassified from archived transactions. Accounting checks do not establish behavioral validity or empirical predictive accuracy. This is not a digital twin of Japan and carries no forecast guarantee.

[Reproduction](REPRODUCE.md) · [Limitations](LIMITS.md) · [Sources and terms](THIRD_PARTY.md) · [Comparison](POLICY.md) · [History](CHANGELOG.md)
Cite CITATION.cff with the commit and seeds. Core code is under ExamA/run. Tests use ExamA and check101.py.

Original code — Copyright (c) 2026 Takafumi Matsuoka (MIT). Original research and results — CC BY 4.0. Third-party materials retain their source terms.
