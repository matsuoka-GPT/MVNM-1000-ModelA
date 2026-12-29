# Validation / 検証概要
Internal Ver.1.0.3 • N7 • seeds 42–46 × 252 months = 1,260 seed-months. All monitored monthly accounting residuals were zero. Restart at 251 reproduced month 252 for each seed. The release short test checks all 12 compressed states and restarts at 11. Boundary cases passed for public cash shortfalls, accrual and recovery of aid and rent, empty and exhausted budgets, limited bank liquidity, asset transfer and debt relief, maturities and open building projects. Boundary interventions are excluded from baseline runs.
シード42～46の各252か月、全1,260ケース月の監査対象会計残差0円。全シードの251→252月再開一致。42の12か月再現・11→12月再開一致。政府資金不足、扶助・家賃の未払と回収、対象なし、予算不足・繰越、銀行流動性不足、債務整理・住宅移転、満期、建築中の境界試験合格。長期結果は内部検証、配布版の新規環境試験は42の12か月。

21-year mean totals per seed (JPY) / 21年累計の5シード平均（円）
| Basis / 基準 | Internal 1.0.2 | Internal 1.0.3 |
|---|---:|---:|
| Fixed initial needs / 共通基準 | 734,422,521.2 | 27,202,872.8 |
| Updated needs / 新版独自基準 | — | 62,298,040.2 |

The 96.30% decrease on the fixed basis reflects combined changes. This does not isolate any policy. Balanced accounts test identities. Reproduction and boundary tests check implementation within tested conditions. Neither establishes empirical accuracy.
共通基準の96.30％減は複数の変更を合わせた結果。住宅移転後の住居費を反映した独自基準との混同や単独政策への帰属を避ける。会計恒等式の成立、試験範囲の技術的妥当性、現実の実証的妥当性は別の問題である。

## Windows PowerShell (place the ESRI workbook in the project root / Excelをルートに配置)
~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 12 --seeds 42
~~~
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
## OSをまたぐ保存状態の検証
Windows 11では圧縮ファイルまで一致しました（PASS — Exact Match）。Linux 6.18.64 x86_64（CPython 3.12.16、NumPy 2.3.5、openpyxl 3.1.5、et_xmlfile 2.0.0、zlib 1.4）でAIによる独立再現試験を行いました。既存環境と新規仮想環境でシード42を各12か月運転し、両方とも正常終了しました。月次94列と全月の展開後データが完全一致し、差はgzipのOS識別子だけでした（PASS — Content Match）。全月で5種類の残差はゼロ、第11月からの再開で第12月も一致し、改変・破損検出を含む96件すべてに合格しました。macOSは参考手順のみで未検証です。

ラボ内では別途シード42～46を各252か月検証しました。計算の再現性、外部研究者による査読、現実経済に対する実証的妥当性は別の評価です。
LinuxとmacOSでは新規展開先で以下を実行します。照合済みExcelがある場合はcurlを省略してください。長期は別の新規展開先で末尾を --months 252 --seeds 42 または --months 252 --seeds 42 43 44 45 46 に変更します。
~~~bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
curl -fL https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/tables/2024ss62_jp.xlsx -o 2024ss62_jp.xlsx
.venv/bin/python -B verify.py 2024ss62_jp.xlsx --months 12 --seeds 42
~~~
gzip第10バイトのOS識別子や圧縮ライブラリにより圧縮表現が変わることがあります。圧縮SHA-256はbaseline/states.csv、展開した生バイトのSHA-256はbaseline/content.csvが参照値です。JSONの整形や許容誤差は使いません。
- PASS — Exact Match は両方一致。
- PASS — Content Match は正常な単一gzipで展開後のみ一致。圧縮差と照合値を記録します。
- FAIL — Content Mismatch は展開後の相違。入力・版・計算を調査します。
- FAIL — Invalid Checkpoint は破損・余分なデータ・不正な保存形式などです。
residuals42.csvのsha256、reference_gzip、content_sha256、statusに月別結果を保存。総合合格には同一環境の再開バイト一致、監査合格、全残差ゼロ、集計完全一致、verified表示と終了コード0も必要です。入力や集計等の別のエラーも失敗です。
