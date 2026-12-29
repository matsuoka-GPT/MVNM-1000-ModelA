# MVNM-1000 Model A • v1.0.2 (internal Ver.1.0.3)
[日本語](README_ja.md)

[Zenodo · v1.0.2](https://doi.org/10.5281/zenodo.25744596) · [All versions / 全版共通](https://doi.org/10.5281/zenodo.25584198)

This research simulator represents a virtual economy informed by 2015 Japanese statistics. It tracks 1,000 synthetic persons in 450 households across seven industries. It supports policy comparisons. It does not forecast Japan. Model A uses baseline taxation. The shared tax adapter is inactive (MV_B4=off). No policy run is included.
The release unifies household purchases, permits need-based use of all term savings, uses lagged cash income, targets a rolling assistance budget and models debt workouts with leaseback. Outcomes can worsen. Five paired 252-month runs use seeds 42–46. Read REPRODUCE.md before starting. Checkpoints from earlier versions are incompatible. See LIMITS.md, CHANGELOG.md and THIRD_PARTY.md.

Takafumi Matsuoka（松岡孝文） · Matsuoka-GPT Thought Experiment Lab · ORCID 0009-0003-1530-4234
GPT, Gemini and Codex assisted research and verification. Original code MIT. Original research materials and simulation results CC BY 4.0. External materials retain their own terms. Cite the version used and report seeds.


Monthly double-entry accounts connect eight institutional sectors through production, jobs, consumption, credit and public finance under funding and supply constraints. We encourage both manual command-line replication and collaborative analysis with product-independent AI agents.
## First experiment
Recommended Windows 11 x64, CPython 3.12.14. Check the distribution checksum and open PowerShell in the extracted directory. Skip the download line if the exact ESRI workbook is already present. The final line checks files only.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
Invoke-WebRequest -Uri 'https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/tables/2024ss62_jp.xlsx' -OutFile .\2024ss62_jp.xlsx
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx
```

Choose one run. Repeat setup in a fresh extraction for each separate run. Long runs can take hours.

### Short run

```powershell
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 12 --seeds 42
```



### 21 years, seed 42

```powershell
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 252 --seeds 42
```



### All five seeds

```powershell
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 252 --seeds 42 43 44 45 46
```

Success means exit code 0 and verified 42 12 for the short run, or one verified line per requested seed. Read monthly gdp, real, employed and gap in exam42-monthly.csv. Every residual column in residuals42.csv must be zero every month. Replace 42 with the selected seed. Content, restart or series mismatches stop the run.
Check logs, workbook edition and SHA, Python version, line endings and free space on errors. Preserve prior outputs and retry in a fresh extraction. Rental affordability screening does not execute purchases. These checks do not validate real-world predictions or isolate policy effects.
## Example AI request
> Read AGENTS.md, reproduce 12 months with seed 42, check residuals, state hashes and restart, then explain GDP, employment and unmet needs with units and limitations. Keep the baseline intact.

[Data](DATA.md) · [Validation](VALIDATION.md) · [Limits](LIMITS.md) · [Agent guide](AGENTS.md) · [Sources](THIRD_PARTY.md) · [Replication](REPRODUCE.md)

## Checkpoint validation across platforms
Windows 11 reproduced the reference checkpoints exactly (PASS — Exact Match). An independent AI-assisted audit ran seed 42 twice for 12 months on Linux 6.18.64 x86_64, once in an existing environment and once in a fresh virtual environment (CPython 3.12.16, NumPy 2.3.5, openpyxl 3.1.5, et_xmlfile 2.0.0, zlib 1.4). Both runs exited successfully. All 94 monthly fields and every decompressed checkpoint matched. Only the gzip OS byte differed (PASS — Content Match). All five residuals were zero each month. Restarting from month 11 reproduced month 12. All 96 checkpoint tests passed, including detection of modified and corrupt data. macOS instructions remain untested.

The lab separately validated seeds 42–46 for 252 months each. Replication checks computational consistency. External peer review and empirical validation are separate questions.
Run in a new extraction with CPython 3.12. For Linux or macOS, use the shell commands below. Skip curl if you already have the verified workbook. To run longer, replace the last arguments with --months 252 --seeds 42 or --months 252 --seeds 42 43 44 45 46 in a fresh directory.
~~~bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
curl -fL https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/tables/2024ss62_jp.xlsx -o 2024ss62_jp.xlsx
.venv/bin/python -B verify.py 2024ss62_jp.xlsx --months 12 --seeds 42
~~~
OS metadata (gzip byte 10) and compression libraries may change compressed bytes. Compare SHA-256 of the file against baseline/states.csv and SHA-256 of its exact decompressed bytes against baseline/content.csv. No JSON reformatting, rounding or numeric tolerance. A single valid gzip member with a valid trailer is required.
- PASS — Exact Match: both digests match.
- PASS — Content Match: only gzip representation differs. Preserve both digests and the warning.
- FAIL — Content Mismatch: decompressed bytes differ. Investigate input, version and computation.
- FAIL — Invalid Checkpoint: unreadable or invalid gzip, extra data or malformed checkpoint.
These labels concern saved states. A successful run also requires exact local restart, all audit checks, zero residuals, matching monthly tables, the verified line and exit code 0. residuals42.csv records measured sha256, reference_gzip, content_sha256 and status per month. Other errors (installation, manifest, restart, ledger or table) remain failures.


## An invitation to human–AI collaborative research

Run the model yourself or work with your AI agent to replicate the baseline, trace transactions, test hypotheses and compare policies. The Matsuoka-GPT Thought Experiment Lab welcomes researchers worldwide to challenge our assumptions and results, propose alternative institutions and extend the model. Share your changes, inputs and checks so others can verify your findings.
