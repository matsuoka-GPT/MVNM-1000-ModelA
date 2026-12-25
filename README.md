# MVNM-1000 Model A — Economic Simulation Framework

**English** · [日本語](README_ja.md)

## [v1.0.1](https://github.com/matsuoka-GPT/MVNM-1000-ModelA/releases/tag/v1.0.1) · Ver.1.0.2

Public v1.0.1 corresponds to internal Ver.1.0.2. This virtual economy supports comparative policy research. In v1.0.0, integer procurement allocations could exceed funding limits. Unpaid corporate VAT, other production taxes, legacy loan interest due to other financial institutions and outstanding bond interest could go unrecorded. The engine now rechecks funding and records paired claims and obligations. Inventory import tax follows cash-settled purchases and carries unpaid tax. A completeness audit reconciles obligations, payments, arrears and recoveries.

Under P2, domestic nonfinancial corporations and the rest of the world settle reciprocal monthly property income together. The parties are assumed to accept offsets even with zero liquidity. Both gross amounts remain identifiable and only the difference moves. Retest if counterparties, common allocation weights, independent liquidity constraints on seven industries and the foreign sector, or the ordering of scheduled payments (JPY 16,730,432 inward versus 5,242,152 outward) change. The offset is a modelling convention. Individual legal rights are outside scope. Contract interest, declared dividends and contingent distributions are pooled. Neither direction carries unmet cash schedules forward, potentially omitting real contractual obligations. Reinvested earnings remain noncash. Other payments also changed priority. Inventory delivery is approximated by cash settlement.

Seeds 42–46 ran for 252 months each. All 1,260 seed-months had zero accounting residuals and zero missing amounts for defined obligations. No funding violations or claim mismatches were detected. Boundary and restart checks passed. Coverage is limited to modelled obligations and does not establish predictive validity. Start fresh.

[Zenodo · version history](https://doi.org/10.5281/zenodo.25584198) · [Zenodo v1.0.0](https://doi.org/10.5281/zenodo.25584199) · [Concept DOI](https://doi.org/10.5281/zenodo.25584198) · [Visual Report](https://matsuoka-gpt.github.io/mvnm/)

MVNM-1000 Model A is an open-source economic simulation framework for comparing economic policies under common initial conditions. Its virtual economy draws on Japanese statistics and institutions from 2015. The project grew out of research on the 安心醸成国家モデル (a model of how public policy can foster economic security). Researchers can use it independently to study other policies. No endorsement of the originating framework is required.

1,000 people in 450 households interact across seven industries and eight institutional sectors. Monthly production, credit, payment and balance-sheet changes are reconciled through stock-flow consistent double-entry accounting.

The model connects consumption, employment, production, taxation, public spending, investment and debt. Researchers can trace how individual decisions interact with institutions to shape macroeconomic outcomes.

## Validation and scope

All 1,260 archived seed-months (five seeds × 252 months) had zero yen SFC residuals. All five paths were recomputed. Accounting checks do not establish behavioral validity or empirical predictive accuracy. This is not a digital twin of Japan and carries no forecast guarantee.

The public code, instructions, validation records and results support replication, independent verification and further research. Use Zenodo-light.zip for the software and Results.zip for analysis and verification only. Do not resume simulations from Results.zip.

[Reproduction](REPRODUCE.md) · [Limitations](LIMITS.md) · [Sources and terms](THIRD_PARTY.md) · [Comparison](POLICY.md) · [History](CHANGELOG.md)
Cite CITATION.cff with the commit and seeds. Core code is under ExamA/run. Tests use ExamA and check101.py.

Author and final responsibility for research and release — Takafumi Matsuoka, Matsuoka-GPT Thought Experiment Lab. GPT, Gemini and Codex assisted with research, development and verification. [ORCID](https://orcid.org/0009-0003-1530-4234)

Original code — Copyright (c) 2026 Takafumi Matsuoka (MIT). Original research and results — CC BY 4.0. Third-party materials retain their source terms.
