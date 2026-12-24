# MVNM-1000 Model A — Economic Simulation Framework

**English** · [日本語](README_ja.md)

[Zenodo v1.0.0](https://doi.org/10.5281/zenodo.25584199) · [Concept DOI](https://doi.org/10.5281/zenodo.25584198) · [Visual Report](https://matsuoka-gpt.github.io/mvnm/)

MVNM-1000 Model A is an open-source economic simulation framework for comparing economic policies under common initial conditions. Its virtual economy draws on Japanese statistics and institutions from 2015. The project grew out of research on the 安心醸成国家モデル (a model of how public policy can foster economic security). Researchers can use it independently to study other policies. No endorsement of the originating framework is required.

1,000 people in 450 households interact across seven industries and eight institutional sectors. Monthly production, credit, payment and balance-sheet changes are reconciled through stock-flow consistent double-entry accounting.

The model connects consumption, employment, production, taxation, public spending, investment and debt. Researchers can trace how individual decisions interact with institutions to shape macroeconomic outcomes.

## Validation and scope

All 1,260 archived seed-months (five seeds × 252 months) had zero yen SFC residuals. After the pre-release reporting fix, seed 42 was rerun and seeds 43–46 were reclassified from archived transactions. Accounting checks do not establish behavioral validity or empirical predictive accuracy. This is not a digital twin of Japan and carries no forecast guarantee.

The public code, instructions, validation records and results support replication, independent verification and further research. Use Zenodo-light.zip for the software and Results.zip for analysis and verification only. Do not resume simulations from Results.zip.

[Reproduction](REPRODUCE.md) · [Limitations](LIMITS.md) · [Sources and terms](THIRD_PARTY.md) · [Comparison](POLICY.md) · [History](CHANGELOG.md)
Cite CITATION.cff with the commit and seeds. Core code is under ExamA/run. Tests use ExamA and check101.py.

Author and final responsibility for research and release — Takafumi Matsuoka, Matsuoka-GPT Thought Experiment Lab. GPT, Gemini and Codex assisted with research, development and verification. [ORCID](https://orcid.org/0009-0003-1530-4234)

Original code — Copyright (c) 2026 Takafumi Matsuoka (MIT). Original research and results — CC BY 4.0. Third-party materials retain their source terms.
