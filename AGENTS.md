# Research agent guide / 研究エージェント向け
Model A is a frozen comparative baseline for a virtual economy. Preserve accounting exactly while aggregating activity. Do not tune outcomes. Reproduce the baseline before a new hypothesis. Never edit reference hashes to force a pass.
基準版を保存し、経済活動は集約しても会計を近似しない。好成績に合わせた調整は禁止。先に基準版を再現する。

1. verify.py verifies inputs, then start.py launches ExamA/run/rev_run.py. rev_order.py handles household decisions, aid5.py assistance, bridge6.py restructuring, engine/ the transactions, ledger and financing. baseline/ holds reference data. exam103.py audits saved states using testT.py, audB.py and observe5.py. See DATA.md and VALIDATION.md.
2. Check double-entry and stock continuity, completeness of incurred obligations, classification, settlement order and constraints, and accuracy of observations. Reconcile each due amount to current settlement plus new arrears. Recovery clears existing claims once. Transfers between deposits do not create income.
3. Follow the README setup in a clean directory. Select one command per extraction.


```powershell
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 12 --seeds 42
# OR
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 252 --seeds 42 43 44 45 46
```

4. Check every residual, the seed, date range and hashes. Record environment, input provenance, version, commit, changes, rationale, tests and unsuccessful runs. Keep synthetic microdata local. Report stocks separately from flows. Do not infer causality from combined changes.
5. Fork to a new version and directory for policy experiments. Keep the same seeds and definitions. Never mix checkpoints or alter the reference. Label modified results separately.
検証は会計整合、義務の記帳、取引分類、決済順序・制約、観測精度の5点。発生額＝当期支払＋新規未払。預金振替は所得に含めず、回収時に再計上しない。別フォルダ・別版で政策変更し、基準版と同じ条件で比較。変更理由、環境、入力SHA、シード、実験期間、失敗、各監査値を保存。統計的な検証と会計の成立は区別する。
## Prompts / 依頼例
> Read AGENTS.md, reproduce 12 months with seed 42, check residuals, state hashes and restart, then explain GDP, employment and unmet needs with units and limitations. Keep the baseline intact.

> AGENTS.mdを読み、シード42で12か月を再現してください。残差・保存SHA・再開一致を確認し、GDP、雇用、購入不足を単位と限界を添えて解説してください。基準版は変更しないでください。

# Release procedure
松岡社長が研究方針と最終承認、GPT参謀が研究設計・依頼・進行・検証、Codexが実装・技術検証・Git管理・公開準備・更新、Geminiが独立監査を担当。
1. 作業は新しい枝で。POLICY.mdを守り、取引ID追加時は税収・社会保険料等の分類登録要否、逆方向、回収、未定義を点検し試験追加。
2. 変更差分・設定・初期入力・依存版・経済結果影響を記録。互換修正PATCH、互換機能MINOR、非互換MAJOR。結果影響は別欄。日英README、履歴、限界、CFF、出典を同時更新。
3. SOURCE.sha256と基準結果は承認済み証跡から更新。新規環境でREPRODUCE.md、会計全月0円、再開・旧版比較を検証。履歴・入れ子圧縮物を含む機密、個人情報、絶対パス、サイズ、ライセンス確認。アーカイブを再読しSHA-256を照合。
4. 監査ZIPを作成。GPT・Gemini監査と松岡社長承認の前に公開・タグ確定禁止。承認後の対象コミットだけに vX.Y.Z。Zenodoは同一研究の新バージョンとして保存し、Concept DOIと版DOIを区別、実在確認後に相互参照と日英HPを更新。旧版を上書きしない。
5. 完了報告は判定、変更規模・影響、松岡社長の判断・操作の3行から開始。


各回の監査実績は役割分担とは別に記録する。初版の今回の公開準備監査はGPT参謀のみ、Gemini不参加。

6. GitHub標準は英語版 README.md、日本語版 README_ja.md も維持し、冒頭で相互リンクする。Zenodo投稿時は著者確認済みのORCIDを登録し、CITATION.cffと照合する。日英の紹介文・書誌情報、公開先、版、検証範囲をZenodoと同期する。

変更時は確定義務の独立照合と相殺条件の検査を実施。旧保存状態を新版へ移さない。

## Windows PowerShell (place the ESRI workbook in the project root / Excelをルートに配置)
~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 12 --seeds 42
~~~
## Agent audit record / エージェント監査記録
Record OS, architecture, Python and zlib versions, pip freeze, commands, input SHA, seed and months. Retain stdout, stderr, exit code and all hash columns. Classify environment, input, gzip, content, restart, accounting and aggregate failures separately. Evaluate accounting independently of economic outcomes. Start modifications only after successful baseline verification. Never change references or pass criteria to obtain a pass.
OS・CPU・Python・zlib・依存版（pip freeze）、入力SHA、実行条件とログを保存。圧縮と展開後のSHAを区別し、環境、入力、圧縮、内容、再開、会計、集計のどこで失敗したか分類。会計残差と経済結果を独立評価し、基準版の再現成功後にのみ改変実験へ進む。参照値や合格条件を変更して通過させる行為は禁止。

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
