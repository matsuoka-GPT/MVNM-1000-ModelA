# MVNM-1000 Model A — Economic Simulation Framework

[English](README.md) · **日本語**

[Zenodo v1.0.0](https://doi.org/10.5281/zenodo.25584199) · [Concept DOI](https://doi.org/10.5281/zenodo.25584198) · [Visual Report](https://matsuoka-gpt.github.io/jp/mvnm/)

MVNM-1000 Model Aは、経済政策を共通の初期条件で比較するためのオープンソースの経済シミュレーション研究基盤です。2015年の日本経済の統計と制度を基に仮想経済を構成します。安心醸成国家モデルの研究から生まれ、他の政策研究にも独立して利用できます。理念への賛同は利用条件に含みません。

1,000人、450世帯、7産業、8制度部門。月ごとに家計・生産者の判断、信用供給と決済を反映し、複式簿記でストックとフローを照合します。消費、雇用、生産、課税、政府支出、投資、債務を結び、個々の判断と制度が経済全体にどう波及するかを調べられます。経済実行は ExamA/run、短期・再開検証は ExamA、税収分類検証は check101.py にあります。

## 検証範囲
5シード×252か月の保存結果で全1,260ケース月のSFC会計残差0円。公開前の税収修正では42を再実行し、43〜46は保存取引を再集計しました。人間の研究責任者と複数AIが設計・実装・監査を分担しました。

会計一致は取引の整合性を検証します。行動仮定の合理性は別に点検し、現実経済の説明力には外部検証が必要です。日本のデジタルツインではなく、予測を保証しません。

公開コード、再現手順、検証記録、計算結果を用いた再現・独立検証・改変・発展的研究を歓迎します。ソフトウェアはZenodo-light.zipに含まれます。Results.zipは分析・検証専用です。運転再開には使えません。

[準備と再現](REPRODUCE.md) · [制約](LIMITS.md) · [出典と権利](THIRD_PARTY.md) · [比較規則](POLICY.md) · [変更履歴](CHANGELOG.md)
引用時は CITATION.cff の名称、版、利用シードとコミットを示してください。

著者・研究および公開の最終責任者　松岡孝文（Takafumi Matsuoka）｜所属　Matsuoka-GPT Thought Experiment Lab。GPT・Gemini・Codexは協働知性による開発・研究・検証協力。 [ORCID](https://orcid.org/0009-0003-1530-4234)

Original code — Copyright (c) 2026 Takafumi Matsuoka (MIT). Original research and results — CC BY 4.0. Third-party materials retain their source terms.
