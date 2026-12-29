# MVNM-1000 モデルA • v1.0.2（内部Ver.1.0.3）
[English](README.md)

[Zenodo · v1.0.2](https://doi.org/10.5281/zenodo.25744596) · [All versions / 全版共通](https://doi.org/10.5281/zenodo.25584198)

2015年日本経済を参考にした1,000人・450世帯・7産業の仮想経済です。政策比較用の基準条件を提供します。日本経済の予測には使えません。共通税処理の選択税制は無効（MV_B4=off）です。
消費判断の一本化、必要時の定期預金全額までの利用、前月現金所得、個別生活保護、家計再建とリースバックを採用。経済成績の改善は前提としません。シード42～46各252か月。REPRODUCE.md、LIMITS.md、CHANGELOG.md、THIRD_PARTY.mdを参照してください。旧版チェックポイントの流用は禁止です。

Takafumi Matsuoka（松岡孝文） · Matsuoka-GPT Thought Experiment Lab · ORCID 0009-0003-1530-4234
GPT, Gemini and Codex assisted research and verification. Original code MIT. Original research materials and simulation results CC BY 4.0. External materials retain their own terms. Cite the version used and report seeds.


8制度部門の取引を毎月複式記帳し、資金・供給制約のもとで生産、雇用、消費、融資、財政の相互作用を追います。通常の端末実行と、製品を問わないAIエージェントとの共同再現・分析を推奨します。
## 最初の実験
Windows 11 x64、CPython 3.12.14を推奨。ZIP展開先でPowerShellを開きます。先に配布チェックサムを照合してください。下の例は内閣府の外部Excelを取得します。既に同名原本がある場合は取得行を省略してください。最終行はファイル照合のみです。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
Invoke-WebRequest -Uri 'https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/tables/2024ss62_jp.xlsx' -OutFile .\2024ss62_jp.xlsx
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx
```

次の3つから1つを選びます。別の実験は新規展開先で準備から行ってください。長期実験は数時間以上かかり得ます。

### 短期・最小実行

```powershell
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 12 --seeds 42
```



### 21年間・シード42

```powershell
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 252 --seeds 42
```



### 正式検証と同じ全5シード

```powershell
.\.venv\Scripts\python.exe -B verify.py 2024ss62_jp.xlsx --months 252 --seeds 42 43 44 45 46
```

正常時は終了コード0、短期なら verified 42 12。全シードでは各seedの verified 行を確認。exam42-monthly.csvは月別でgdp名目、real実質、employed雇用人数、gap独自購入不足。residuals42.csvの全residual列が毎月0であることを確認します。末尾の42は対象シードに読み替えてください。展開後SHA・再開・集計の不一致は停止します。
エラー時はlogsの末尾、外部Excelの版とSHA、Python版、改行変換、空き容量を確認。既存出力を削除せず新規展開で再試行してください。住宅購入能力判定は賃貸から持ち家への移行を実行しません。検証は現実の実証や個別政策の因果証明を意味しません。
## AIへの依頼例
> AGENTS.mdを読み、シード42で12か月を再現してください。残差・保存SHA・再開一致を確認し、GDP、雇用、購入不足を単位と限界を添えて解説してください。基準版は変更しないでください。

[Data](DATA.md) · [Validation](VALIDATION.md) · [Limits](LIMITS.md) · [Agent guide](AGENTS.md) · [Sources](THIRD_PARTY.md) · [Replication](REPRODUCE.md)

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


## 人間とAIによる協働研究への招待

松岡×GPT思考実験ラボは、世界中の研究者が直接、または各自のAIエージェントとともに、再現実験、構造分析、仮説検証、政策比較を行うことを歓迎します。仮定や結果を批判的に検証し、異なる制度を提案してモデルを発展させてください。第三者が検証できるよう変更点、入力、検証方法の共有を推奨します。
