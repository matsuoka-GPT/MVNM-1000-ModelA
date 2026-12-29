# v1.0.2 / Ver.1.0.3
Household decision, liquidity, cash observation, corporate decision basis, assistance, debt workout and leaseback revisions. Handle absence of a legacy principal transaction after payoff. These changes affect simulated results. Recompute comparisons on a consistent baseline.
家計・法人の判断、預金利用、元帳観測、扶助、家計再建とリースバックを更新。完済後の元本取引が存在しない月に対応。新旧で結果が変わるため同一版で政策を比較する。
## v1.0.1 — Model A Ver.1.0.2

Public v1.0.1 corresponds to internal Ver.1.0.2. This virtual economy supports comparative policy research. In v1.0.0, integer procurement allocations could exceed funding limits. Unpaid corporate VAT, other production taxes, legacy loan interest due to other financial institutions and outstanding bond interest could go unrecorded. The engine now rechecks funding and records paired claims and obligations. Inventory import tax follows cash-settled purchases and carries unpaid tax. A completeness audit reconciles obligations, payments, arrears and recoveries.

Under P2, domestic nonfinancial corporations and the rest of the world settle reciprocal monthly property income together. The parties are assumed to accept offsets even with zero liquidity. Both gross amounts remain identifiable and only the difference moves. Retest if counterparties, common allocation weights, independent liquidity constraints on seven industries and the foreign sector, or the ordering of scheduled payments (JPY 16,730,432 inward versus 5,242,152 outward) change. The offset is a modelling convention. Individual legal rights are outside scope. Contract interest, declared dividends and contingent distributions are pooled. Neither direction carries unmet cash schedules forward, potentially omitting real contractual obligations. Reinvested earnings remain noncash. Other payments also changed priority. Inventory delivery is approximated by cash settlement.

Seeds 42–46 ran for 252 months each. All 1,260 seed-months had zero accounting residuals and zero missing amounts for defined obligations. No funding violations or claim mismatches were detected. Boundary and restart checks passed. Coverage is limited to modelled obligations and does not establish predictive validity. Start fresh.

### 日本語

内部正式正本 Ver.1.0.2 に対応する公開版 v1.0.1。政策比較用の仮想経済で、支払義務の成立と記帳を検証できるようにした。旧版では円換算後の調達配分が資金上限を超える場合があり、法人VAT、その他生産税、その他金融機関向け既存貸付利息、既存債券利息の不足分が未払・未収に残らない経路があった。配分を再検査し、確定義務の支払・未払・回収を照合する。在庫輸入税は現金決済で成立した輸入額に比例し、未納を計上する。

対外財産所得は同時相殺＋P2を採用。国内法人と海外部門の当月分を双方の手元資金がゼロでも対応額まで相殺し、両方向の総額を記帳して差額だけを移す。海外発16,730,432円が国内発5,242,152円を上回り、共通の産業配分と7産業別・海外の独立資金制約が前提。主体・大小関係・配分・制約を変える場合は再検証する。個別契約や法的相殺権は再現しない。契約利息・決議済み配当・未確定分配を区別できず、現金予定の未達を双方向とも繰り越さないため、現実の確定債務を落とし得る。再投資収益は非現金のまま。旧方式との差には他支払いとの優先順変更が含まれる。在庫の引渡しと決済も分離しない。

シード42〜46を各252か月運転し、1,260ケース月で会計残差と検証対象の確定義務の未記帳は全月0円。資金制約違反と債権債務不一致は0件。境界・保存再開試験に合格。検証は定義した義務に限られ、予測精度を保証しない。旧保存状態は使用不可。

## Post-release documentation / 公開後の文書更新（main）

English is now the default README. Both languages follow the Zenodo abstract. The citation includes the verified ORCID. The v1.0.0 tag, archives and model are unchanged.

標準READMEを英語に切り替え、日本語版をREADME_ja.mdに移動。Zenodoの概要と著者ORCIDを反映し、公開運用規則を更新。初版タグ・配布物・経済計算への変更なし。

# 1.0.0 · first public version / 初回公開
Internal 1.0.1 → external 1.0.0 (tag v1.0.0). Internal 1.0.0 was never a public release.
公開前に private_consumption 中の vat 誤認、滞納税回収の帰属、在庫輸入税の逆方向支払を訂正。取引ID・当事者・決済区分による現金純税収に変更。政府販売、社会保険料、支出の内訳も再分類。既存経済判断・決済・GDPへの変更なし。
The reporting fix excludes sales from VAT, maps arrears to their original tax and signs reverse import payments. No economic rule changed.


Release preparation · metadata, attribution and source notices updated. Computation and input files unchanged.

Original code — Copyright (c) 2026 Takafumi Matsuoka (MIT).
