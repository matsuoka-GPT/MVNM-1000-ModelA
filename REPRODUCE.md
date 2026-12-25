# Reproduce / 再現
Windows x64, CPython 3.12.14, UTF-8. Use an empty checkout per mode. No -O. Do not import old checkpoints. From [ESRI](https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/2024_kaku_top.html) obtain ストック編 → 金融資産・負債の残高 → 金融機関の内訳 (2024ss62_jp.xlsx). 平成２７ row 77, columns B:K provide sector weights. Keep the workbook unchanged outside the repository. SHA-256 beb078809faeb547647d66eaef23c985f3b550a779a90558bf466f531dce15e6. Stop on a mismatch.

    python -m venv .venv
    .venv/Scripts/python -m pip install -r requirements.txt
    .venv/Scripts/python -B verify.py ../2024ss62_jp.xlsx --mode full

check verifies files only. short runs five initializations twice, 101 + 21 checks, 12 months and restart. full also runs seed 42 from scratch, compares A42.csv and restarts months 127–129. five adds 43–46 from scratch without byte comparison for those four. Check ExamA/run/valid and ExamA/*resume.csv. Exact compressed bytes can depend on platform and zlib. Use only these entry points. Historical module entry points are not supported.

モードごとに新規展開。初期値生成と実行は同一条件。資料庫の分析用JSONは集計補正版で再開不可。monthly.csvは月次、annual.csvは年度、total.csvは各シード全期間。税収は政府の純現金受取。残高とフローを区別する。


v1.0.1 adds limits102.py and audit102.py to short/full/five. The audit reads the included taxbase.json and checks each generated month. Results.zip contains aggregate CSVs only. Zenodo-light.zip includes GitHub.zip. Use the versioned Release asset for byte checks.
公開版は初期年齢の照合に同梱のages.jsonを使用。集計CSVには個票を含めず、保存再開には使用できません。
