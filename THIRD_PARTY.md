# Attribution and redistribution / 出典・加工・再配布

Author and research/release lead — Takafumi Matsuoka (松岡孝文), Matsuoka-GPT Thought Experiment Lab. GPT, Gemini and Codex supported development and verification.

MIT applies to original software only. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) applies to original research materials and original simulation outputs only. Credit the author, title, version and source, link the license and indicate changes. External data and third-party rights are excluded from both grants. No official endorsement. See SOURCES.csv for providers, locations and available input hashes. All transformations below were made by the lab.

## 出典対応
各省庁の公表統計からラボが抜粋・推計・編集・加工した独自の仮想経済。行政機関の公式推計や実在個人の個票ではない。元のExcel、PDF、図版、ロゴ、調査票は配布しない。下記は利用資料群の対応で、全セルの復元表ではない。SOURCES.csvの local SHA matched は保存原本との照合、record は過去の出典記録による。空欄は取得時ハッシュなし。SNA追加表は年度別索引とファイル名を併記。

- 総務省 平成27年産業連関表（基本表、107部門、輸入、雇用）を7産業に集約。step6a_* は月換算等、linked_d、products_d、w_io は基本表の産品コード・名称と数値抜粋に境界分類・購入主体・モデル額等を付加。原資料の項目名と数値に独自の権利を主張しない。
- 総務省 平成27年国勢調査・労働力調査、厚生労働省 平成27年国民生活基礎調査等から人口・世帯・就業の分布を縮尺化。person_household、L252_initial_people、swaps は人工IDと初期割当。
- 内閣府経済社会総合研究所 [2024年度国民経済計算](https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/2024_kaku_top.html) の2015年値等からstep6b1_rev1_*、L252_initial_bs、refs_f、残高・取引設定を作成。refs_fはファイル・シート・セル・円換算を保持。金融相手勘定表は制度部門総額とss5、ss61、ss62等から推計。年末統制と年度末比率の違い、金・SDRの例外はsource欄参照。実行用2024ss62_jp.xlsxは各自で取得（REPRODUCE.md）。
- 総務省2014年全国消費実態調査、2015年家計調査、厚労省2016年国民生活基礎調査等の集計値をh.json、settings_r.json等に抜粋。所得順位・階級頻度・乱数・部門総額を組み合わせた450世帯の合成配列がrev1/book.npz。初期分布の近似である。
- E2_inputs.zip、1.gz、ages.jsonは先行計算の状態や参照値。Results.zipは5経路の計算結果。派生額や入力由来の初期値が含まれる。元資料相当部分は原典条件を優先。分析用結果は再開不可。
- 財務省法人企業統計の利益率および日本銀行の2016年資金循環統計改定告知は参考資料。原文、図、日銀時系列の転載を許諾するものではない。

## Conditions
出典・加工主体・変更内容を表示し、第三者著作物、別規約、個別注記を優先する。数値自体と著作物としての編集・表現を区別する。各原典へのリンクはSOURCES.csv。
[公共データ利用規約1.0](https://www.digital.go.jp/resources/open_data/public_data_license_v1.0) /
[内閣府](https://www.cao.go.jp/notice/rule.html) /
[e-Stat](https://www.e-stat.go.jp/terms-of-use) /
[総務省統計局](https://www.stat.go.jp/info/riyou.html) /
[厚生労働省](https://www.mhlw.go.jp/chosakuken/) /
[財務省](https://www.mof.go.jp/about_mof/notice/index.html) /
[日本銀行本体](https://www.boj.or.jp/about/copyright.htm) /
[日銀時系列](https://www.stat-search.boj.or.jp/info/notice.html)

日銀は商用転載等を一般の転載条件から除外。原資料の再利用時は利用者自身で確認する。CPython (PSF), NumPy (BSD-3-Clause and bundled components), openpyxl and et_xmlfile (MIT) are installed separately. No dependency binaries are included.

Original code — Copyright (c) 2026 Takafumi Matsuoka (MIT). Original research and results — CC BY 4.0. Third-party materials retain their source terms.

## Inactive tax dependency / 無効な共通税制依存
ExamA/run/engine/b4.py and b4.json, b4coeff.csv, b4rules.csv, b4mix.csv, b4moves.csv in ExamA/run are loaded or hashed at import. MV_B4=off sets all seven multipliers to one. Retain these files. No alternative tax scenario is validated here.
総務省等の平成27年産業連関表（SOURCES.csvのio2015_basic・mid）をラボが加工。税率、区分、REPORT印の7行の代理配分、移動表、構成比および係数はラボのモデル設定・計算であり公表統計そのものではない。REPORTは内部検討の識別子。原資料の転載なし。https://www.e-stat.go.jp/terms-of-use
The lab processed Japan's 2015 input-output statistics. REPORT marks seven proxy allocations by the lab. Tier assignments, weights and rates are research assumptions. Original lab configuration and derived tables CC BY 4.0, software MIT. Underlying source rights remain with their providers.
