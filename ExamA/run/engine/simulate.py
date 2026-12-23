import revenue101
from engine import *
from activity import build_actual
from price_policy import quantity
from labor_policy import collect, prepare
from capital_policy import close_capital, ASSETS, REV5, nfc_result
from gate import state_open
from extensions import IndustryCash
from structure import opening_state
import json,hashlib,sys,traceback

PREFIX="step6c_rev2_"
TABLES=defaultdict(list)
CONFIG=json.loads((ROOT/"config.json").read_text(encoding="utf8"))
def add(table,month,rows):
    TABLES[table].extend(dict(month=month,**r) for r in rows)
def write_json(name,v):
    (OUT/(PREFIX+name+".json")).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
def digest(s):
    return hashlib.sha256(json.dumps(s,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def dataset(stem):
    return readfile(IN/"month1"/("step6b2_rev1_"+stem+".csv"))
def track(month,tx,finance,closing,opening,gdp,stats,industry,wallet,minimum,arrears,miss,purchase,term,receipt_cost):
    cash=Counter();bank=Counter();reserves=Counter()
    templates=ref("monthly_transaction_plan")
    w=IndustryCash(0)
    for t in tx:
        a,b,item=t["payer"],t["recipient"],t["item"];n=val(t)
        if t["settlement"] in ("cash","arrears_payment"):
            p,q=w.parts(t,n)
            for f in F:
                for k,amount in (("receipts",q.get(f,0)),("payments",p.get(f,0))):
                    if not amount:continue
                    group="investment" if t["category"]=="capital" and (k=="payments" or not t["io_cell"].startswith("Y/")) else "financial" if t["category"]=="financial" or "interest" in item or "dividend" in item else "operating"
                    if item=='construction_collection':group='operating'
                    cash[f,group,k]+=amount
            if a=="ROW":cash["ROW",item,"out"]+=n
            if b=="ROW":cash["ROW",item,"in"]+=n
            if b=="G":
                group=revenue101.receipt(t)
                bank["G",group]+=n
            if a=="G" and revenue101.identify(t):
                bank["G","tax"]-=n
                continue
            if a=="G":
                group="interest" if "interest" in item else "benefits" if "benefit" in item or "assistance" in item else "government_consumption" if "government_consumption" in item or t["io_cell"].startswith(("D/","M/")) else "fixed_capital" if t["category"]=="capital" else "other_payments"
                bank["G",group]-=n
    for f in F:
        add("industry_cashflow",month,[dict(industry=f,flow=k,receipts_yen=cash[f,k,"receipts"],payments_yen=cash[f,k,"payments"],
                         net_yen=cash[f,k,"receipts"]-cash[f,k,"payments"]) for k in ("operating","investment","financial")])
    for row in closing:
        p=row["sector"];side=row["side"];k=row["item"];n=val(row,"closing_yen")
        if p=="BANK":
            if k.startswith("cb_reserves / CB") and side=="financial_asset":bank["BANK","reserves"]=n
            if side=="liability" and k.startswith("bank_transaction_deposit"):bank["BANK","transaction_deposits"]+=n
            if side=="liability" and k.startswith("bank_time_deposit"):bank["BANK","term_deposits"]+=n
            if side=="financial_asset" and k.startswith(("treasury_bills","jgb")):bank["BANK","government_securities"]+=n
            if side=="financial_asset" and k.startswith("loans"):bank["BANK","loans"]+=n
            if side=="equity":bank["BANK","equity"]=n
        if p=="G" and side=="liability" and k.startswith(("treasury_bills","jgb","local_bonds")):bank["G","securities"]+=n
        if p=="G" and side=="financial_asset" and k=="government_deposit / CB":bank["G","deposit_close"]=n
    add("government_results",month,[dict(metric=k,amount_yen=n) for (p,k),n in bank.items() if p=="G"])
    add("bank_results",month,[dict(metric=k,amount_yen=n) for (p,k),n in bank.items() if p=="BANK"]+[
        dict(metric="secondary_bill_purchases",amount_yen=purchase),dict(metric="term_conversions",amount_yen=term)])
    add("row_settlement",month,[dict(item=k,direction=q,amount_yen=v) for (p,k,q),v in cash.items() if p=="ROW"]+[
        dict(item="opening",direction="stock",amount_yen=opening),dict(item="minimum",direction="stock",amount_yen=minimum),
        dict(item="unpaid_current",direction="diagnostic",amount_yen=miss),dict(item="carried_arrears",direction="stock",amount_yen=arrears)])
    household_cash=Counter()
    for t in tx:
        p,q=t["payer"],t["recipient"]
        if t["settlement"]=="cash" and t["category"] not in ("financial","capital") and p!=q and "HH" in (p,q):
            household_cash[t["item"]]+=val(t)*(1 if q=="HH" else -1)
    add("household_results",month,[dict(metric=k,amount_yen=v) for k,v in household_cash.items()]+[
        dict(metric="net_current_cash",amount_yen=sum(household_cash.values()))])
    add("monthly_gdp",month,[dict(production_yen=gdp[0],expenditure_yen=gdp[1],income_yen=gdp[2],
        real_2015_price_proxy_yen=gdp[0],residual_yen=max(gdp)-min(gdp))])
    add("monthly_macro",month,[dict(**stats,gdp_yen=gdp[0],active_industries=sum(val(r,"output")>0 for r in industry),
                        row_cash_shortfall_yen=miss,row_bill_sales_yen=purchase,row_term_conversion_yen=term)])
    demand=Counter()
    for r in read("final_demand"):demand[r["use"]]+=val(r,"total_month_yen")
    add("final_demand",month,[dict(use=k,baseline_yen=n,actual_yen=stats.get(k,0),fill_ratio=stats.get(k,0)/n)
         for k,n in demand.items() if n and k!="inventory_change"])

def month_one():
    prior=json.loads((IN/"month1.json").read_text(encoding="utf8"))
    mapping={"industry_production":"industry_results","industry_liquidity":"industry_liquidity","subperiod_results":"subperiod_results",
        "inventory_rollforward":"inventory_rollforward","essential_input_constraints":"essential_input_constraints","material_replenishment":"material_replenishment",
        "row_financing":"row_financing","receivables_payables":"receivables_payables","transaction_results":"transaction_results",
        "transaction_flow_matrix":"transaction_flow_matrix","monthly_balance_sheets":"closing_balance_sheet","financial_counterparts":"financial_counterparts",
        "sector_flow_balance":"sector_flow_balance"}
    for new,old in mapping.items():add(new,1,dataset(old))
    track(1,dataset("transaction_results"),[],dataset("closing_balance_sheet"),10604518,prior["gdp"],prior["stats"],
           dataset("industry_results"),[],prior["lowest_liquidity"]["ROW"],0,0,0,0,0)

def advance(state,month,dynamics=None,pricing=None,labor=None,diagnose_labor=False,investment=None,credit=None):
    opening_hash=digest(state)
    tx,batches,inventory,constraints,industry,stats,gdp,opening,income,limits,extra=build_actual(
        dict(replenish=True,row_financing=True,accrual=True,industry_cash=True,dynamics=dynamics,pricing=pricing,labor=labor,investment=investment,credit=credit,
             Individual_Procurement_Constraint=CONFIG['Individual_Procurement_Constraint'],
             Timely_ROW_Financing=CONFIG['Timely_ROW_Financing'],
             **{k:v for k,v in CONFIG.items() if k in ('Input_Characteristic_Classification',
                  'Institutional_Allocation_Revision','Financial_Capital_Allocation_Revision')}),state,month)
    ledger=Ledger(state)
    assert not ledger.rows
    tfm,result=roll(ledger,tx)
    if getattr(__import__('home_g'),'projects',False):__import__('renew23').assets(ledger)
    closing=ledger.close()
    add("fiscal_corporate_tax",month,extra["tax_rows"])
    add("fiscal_government_funding",month,extra["government_funding"])
    claims_by_key={(r["instrument_id"],r["holder"],r["issuer"]):
        ledger.b[r["holder"],"financial_asset:"+r["instrument_id"]+" / "+(r["issuer"] or "issuerless")]
        for r in ledger.claims}
    for group,holder in (("tax_rows","G"),("government_funding","HH")):
        for row in extra[group]:
            issuer=row.get("sector","G")
            balance=row.get("closing_tax_arrears_yen",row.get("closing_arrears_yen"))
            assert balance==claims_by_key.get(("payable:"+row["template_id"],holder,issuer),0)
    from financial_reconstruction import classify, sector_bridge
    from integrated_accounts import accounts
    fiscal = classify(tx,state["financial"],state.get("credit_state"))
    if fiscal:
        bridge = sector_bridge(fiscal)
        assert all(r["reconstruction_residual_yen"] == 0 for r in bridge)
        price = Fraction(next((str(r["price_index"]) for r in extra["price_rows"] if r["industry"]=="F6"), "1"))
        by_sector, integrated = accounts(tx, fiscal, ledger, closing, extra["nominal"], gdp, stats, price)
        add("financial_interest_classification",month,fiscal)
        add("financial_interest_income_bridge",month,bridge)
        assert all(r['net_worth_residual_yen']==r['finance_residual_yen']==0 for r in by_sector), by_sector
        add("institutional_income_saving",month,by_sector)
        add("integrated_gdp",month,[integrated])
    wallet=extra["wallet"]
    assert sum(wallet.balance.values())==ledger.cash("NFC")
    assert all(r["closing_units"]>=0 for r in inventory)
    position=[]
    for r in ledger.claims:
        h,i,k=r["holder"],r["issuer"],r["instrument_id"]
        amount=ledger.b[h,"financial_asset:"+k+" / "+(i or "issuerless")]
        position.append(dict(r,closing_asset_yen=amount,closing_liability_yen=amount if i else None))
    assert sum(val(r,"closing_cost_yen") for r in inventory)==next(val(r,"closing_yen") for r in closing if r["sector"]=="NFC" and r["item"]=="inventory")
    arrears=[dict(instrument=r["instrument_id"],debtor=r["issuer"],creditor=r["holder"],carry_yen=r["closing_asset_yen"])
             for r in position if r["instrument_id"].startswith("payable:") and r["closing_asset_yen"]]
    result_state=dict(balance_sheet=[dict(r,amount_yen=r["closing_yen"]) for r in closing],
         financial=[dict(r,opening_yen=r["closing_asset_yen"]) for r in position],
         inventory=inventory,industry_liquidity=[dict(industry=f,closing_yen=wallet.balance[f]) for f in F],
         arrears=arrears,open_orders=state.get("open_orders",[]))
    if dynamics:
        intermediate=Counter()
        for row in tx:
            if row["io_cell"].startswith("D/"):
                intermediate[row["supply_industry"]]+=quantity(row)
        sales=Counter();short=Counter()
        for row in extra["demand_rows"]:
            f=row["industry"]
            sales[f]+=row["realized_sales_units"]
            short[f]+=row["funded_supply_gap_units"]
        for row in tx:
            if row['item']=='major_repair':sales['F2']-=quantity(row)
        result_state["dynamic_feedback"]={f:dict(sales=sales[f]+intermediate[f],
             intermediate_sales=intermediate[f],funded_supply_gap=short[f],plan=extra["planning"][f]["plan_units"]) for f in F}
        if dynamics.get("revisions",{}).get("B"):
            for row in extra["effective"]:
                result_state["dynamic_feedback"][row["industry"]]["funded_supply_gap"]+=row["forecast_addition_units"]
            add("effective_demand",month,extra["effective"])
        if dynamics.get("revisions",{}).get("A"):
            for f in F:
                result_state["dynamic_feedback"][f]["self_use"]=sum(quantity(t) for t in tx
                     if t["io_cell"]==f"D/{f}/{f}")
        add("restart_diagnostics",month,extra["restart_log"])
        add("demand_diagnostics",month,extra["demand_rows"])
        for f,r in extra["planning"].items():
            production=industry[f]["output"]
            assert 0<=production<=r["plan_units"]<=r["capacity_units"]
            add("production_adjustment",month,[dict(r,actual_units=production,feedback_month=month-1 if state.get("dynamic_feedback") else 0)])
    if pricing:
        result_state["price_signals"]=extra["next_prices"]
        nominal=extra["nominal"]
        add("nominal_real_gdp",month,[{k:v for k,v in nominal.items() if k!="costs"}|
                                    dict(real_production_yen=gdp[0],real_expenditure_yen=gdp[1])])
        add("production_costs",month,nominal["costs"])
        add("price_adjustment",month,extra["price_rows"])
        add("household_price_response",month,extra["household_rows"])
    if labor is not None or diagnose_labor:
        info=extra["labor_state"]
        work=extra["labor_rows"]
        events=extra["labor_events"]
        counts=extra["labor_counts"]
        if info is None:info,work,events,counts=prepare(None,extra["planning"],{},month,None)
        metrics,families,persons,reconciliation=collect(tx,info,work,counts,extra["nominal"],industry,labor)
        metrics.update(household_opening_liquid_yen=opening["HH"],household_closing_liquid_yen=ledger.cash("HH"),
                       net_deposit_drawdown_yen=max(0,opening["HH"]-ledger.cash("HH")))
        if labor is not None:
            result_state["labor_state"]=info
            for r in work:assert r["actual_output_units"]<=r["combined_capacity_units"]
            claims={r["instrument_id"].split(":",1)[1]:r["closing_asset_yen"] for r in position
                    if r["instrument_id"].startswith("payable:") and r["holder"]=="HH"}
            assert all(sum(x.values())==claims[k] for k,x in info["payroll_arrears"].items())
        add("labor_market",month,[metrics])
        add("employment_adjustment",month,work)
        add("employment_transitions",month,events)
        add("household_income",month,families)
        add("employment_people",month,persons)
        add("employer_household_reconciliation",month,reconciliation)
    assert digest(state)==opening_hash
    inds=[dict(industry=f,**dict(industry[f])) for f in F]
    financial_sales=[r for r in tx if r["settlement"]=="bill_sale"]
    deposit_sales=[r for r in tx if r["settlement"]=="conversion" and r["payer"]=="ROW"]
    row_unpaid=sum(r["unmet_yen"] for r in limits if r["payer"]=="ROW")
    buys=sum(val(r) for r in financial_sales)
    terms=sum(val(r) for r in deposit_sales)
    for k,v in (("industry_production",inds),("industry_liquidity",[dict(industry=f,opening_yen=wallet.open[f],minimum_yen=wallet.low[f],closing_yen=wallet.balance[f],unmet_yen=wallet.short[f]) for f in F]),
       ("subperiod_results",batches),("inventory_rollforward",inventory),("essential_input_constraints",constraints),("material_replenishment",extra["replenishment"]),
       ("row_financing",extra["financing"]),("receivables_payables",arrears),("transaction_results",result),("transaction_flow_matrix",tfm),
       ("monthly_balance_sheets",closing),("financial_counterparts",position),("journal",ledger.rows),("constraint_events",limits),
       ("financial_asset_sales",financial_sales),("sector_flow_balance",[dict(sector=p,net_lending_yen=sum(r[p] for r in tfm if r["category"]!="financial"),
          financial_net_yen=-sum(r[p] for r in tfm if r["category"]=="financial")) for p in S]),
       ("capital_stock",[r for r in closing if r["side"]=="nonfinancial_asset" and r["item"] in ("housing","buildings_structures","equipment","intellectual_property")])):
        add(k,month,v)
    for name, key in (('individual_procurement_constraints','procurement'),('industry_propagation','propagation'),
                      ('input_fulfillment','fulfillment'),('row_financing_limits','funding_limits'),('row_financing_timing','financing')):
        add(name,month,extra[key])
    assert all(r['term_used_yen']<=r['term_limit_yen'] and
               r['bills_used_yen']<=r['bill_limit_yen'] for r in extra['funding_limits'])
    if investment:
        capital=extra["capital_state"]; capital_rows=extra["capital_rows"]
        deliveries=close_capital(capital,capital_rows,tx,ledger,state,industry,extra["planning"],
             result_state["dynamic_feedback"],month,investment,extra["capital_orders"],extra["capital_templates"],wallet.balance)
        import distribution2
        if "R" in distribution2.mode:
            owner = nfc_result(tx, capital_rows) if REV5 in ("Y2", "Y3") else {}
            for row in nominal["costs"]:
                f = row["industry"]
                capital[f]["signals"]["operating_and_mixed_yen"] = owner.get(f, row["net_operating_and_mixed_yen"])
        result_state["capital_state"]=capital
        by_labor={r["industry"]:r for r in extra["labor_rows"]}
        for f,r in capital_rows.items():
            labor_cap=by_labor[f]["labor_capacity_units"]
            unfixed=r["unlimited_plan_units"]
            plant=r["fixed_capacity_units"]
            actual=r["actual_units"]
            r.update(labor_capacity_units=labor_cap, labor_limited_plan_units=extra["planning"][f]["plan_units"],
                plant_and_labor_overlap_units=max(0,unfixed-max(plant,labor_cap)),
                isolated_capital_gap_upper_units=max(0,min(unfixed,labor_cap)-plant),
                isolated_labor_gap_upper_units=max(0,min(unfixed,plant)-labor_cap),
                other_supply_gap_units=max(0,extra["planning"][f]["plan_units"]-actual))
            assert 0<=actual<=min(plant,labor_cap)
        add("productive_fixed_capital",month,capital_rows.values())
        add("equipment_deliveries",month,deliveries)
        add("retained_orders",month,extra["shared_trace"])
        add("equipment_pipeline",month,[dict(industry=f,**lot) for f,v in capital.items() for lot in v["pipeline"]])
        add("equipment_constraint_trace",month,extra["restart_log"])
        add("equipment_activations",month,[dict(industry=f,activation_units=r["activation_units"]) for f,r in capital_rows.items()])
    cap_txs=[t for t in tx if t["category"]=="capital" and t["io_cell"].startswith("Y/")]
    if investment:
        add("capital_formation",month,[dict(nominal_gfcf_yen=sum(val(t) for t in cap_txs),
            real_gfcf_units=sum(quantity(t) for t in cap_txs),
            depreciation_yen=sum(val(t) for t in tx if t["gdp_component"]=="cfc"))])
    if credit:
        from credit_policy import PRINCIPAL, INTEREST, DEPOSIT
        result_state["credit_state"]=policy=extra["credit_state"]
        ops=Counter()
        observed_receipts=[]
        final_units=Counter()
        for t in tx:
            if t["io_cell"].startswith("Y/") and t["io_cell"].endswith("/domestic_month_yen"):
                final_units[t["io_cell"].split("/")[1]]+=quantity(t)
                if (t["settlement"]=="cash" and t["recipient"]=="NFC"
                    and t["payer"] in ("HH","G","NPISH") and t["supply_industry"] in F):
                    observed_receipts.append(dict(payer=t["payer"],industry=t["supply_industry"],
                        phase=int(t["phase"]),io_cell=t["io_cell"],yen=val(t)))
            if t.get('arrears_instrument')=='construction_due' and t['settlement']=='arrears_payment':
                ops['F2']+=val(t)
            if t.get('offset26'):ops['F2']+=t['offset26']
            if t.get('item')=='capital_transfer26':ops['F2']-=val(t)
            if t.get('waive26'):ops['F2']+=val(t)
            if t["settlement"]!="cash" or not t["io_cell"]:continue
            pay,receive=wallet.parts(t,val(t))
            if t["category"]=="current":ops.subtract(pay)
            if t["category"]=="current" or (t["category"]=="capital" and t["io_cell"].startswith("Y/")):
                ops.update(receive)
        for f in F:
            history=policy["history"].get(f,[])
            policy["history"][f]=[*history,ops[f]][-(12 if __import__("credit_policy").rules else credit["history_months"]):]
        policy["last_capacity"]=extra["credit_bank"]
        if __import__('home_g').projects:
            hx=__import__('home_g').active
            policy['other24']=max(0,industry['F2']['final_demand']-hx['ordered']+industry['F2']['output']-industry['F2']['final_sold'])
        policy["external_final_receipts"]=observed_receipts
        policy["goods_final_units"]=dict(final_units)
        timing=[dict(industry=r["industry"],**p) for r in extra["credit_decisions"]
                for p in r.pop("cash_path",[])]
        add("working_cash_timing",month,timing)
        add("working_procurement_estimate",month,extra["procurement_estimate"])
        policy["last_approvals"]=extra["credit_decisions"]
        for r in extra["debt_service"]:
            assert r["opening_principal_yen"]+r["draw_yen"]-r["principal_paid_yen"]==r["principal_yen"]
        total_principal=sum(r["principal_yen"] for r in policy["loans"])
        total_unpaid=sum(r["unpaid_interest_yen"] for r in policy["loans"])
        assert total_principal==ledger.b["BANK","financial_asset:"+PRINCIPAL+" / NFC"]
        assert total_unpaid==ledger.b["BANK","financial_asset:"+INTEREST+" / NFC"]
        principal_created=sum(r["executed_yen"] for r in extra["credit_decisions"])
        repaid=sum(r["principal_paid_yen"] for r in extra["debt_service"])
        assert principal_created<=extra["credit_bank"]["credit_capacity_yen"]
        paid_interest=sum(r["interest_paid_yen"]+r["prior_interest_paid_yen"] for r in extra["debt_service"])
        deposit_total=sum(-v for (p,k),v in ledger.b.items() if p=="BANK" and k.startswith(("liability:bank_transaction_deposit","liability:bank_time_deposit")))
        add("credit_demand",month,extra["credit_decisions"])
        if 'homes' in policy:
            import home_g
            h=home_g.active
            principal_created+=h['draw']
            repaid+=sum(r['principal_paid_yen'] for r in h['schedule'])
            paid_interest+=sum(r['interest_paid_yen']+r['prior_interest_paid_yen'] for r in h['schedule'])
            total_principal+=sum(r['principal_yen'] for r in policy['homes'])
            total_unpaid+=sum(r['unpaid_interest_yen'] for r in policy['homes'])
        add("credit_debt_service",month,extra["debt_service"])
        add("credit_bank",month,[dict(extra["credit_bank"],closing_loans_yen=sum(v for (p,k),v in ledger.b.items() if p=="BANK" and k.startswith("financial_asset:loans")),
             closing_bank_equity_yen=-ledger.b["BANK","equity:net_worth"],closing_deposits_yen=deposit_total,
             closing_reserves_yen=ledger.cash("BANK"),bank_equity_change_yen=-ledger.b["BANK","equity:net_worth"]-extra["credit_bank"]["bank_equity_yen"],
             current_interest_yen=sum(r["interest_due_yen"] for r in extra["debt_service"]))])
        add("credit_money",month,[dict(created_yen=principal_created,destroyed_yen=repaid,net_new_credit_yen=principal_created-repaid,
             interest_paid_yen=paid_interest,principal_yen=total_principal,unpaid_interest_yen=total_unpaid,
             closing_deposits_yen=deposit_total,other_deposit_change_yen=deposit_total-extra["credit_bank"]["opening_deposits_yen"]-principal_created+repaid+paid_interest)])
        add("credit_transactions",month,[r for r in result if r["settlement"].startswith("credit_")])
    if extra.get("desk_g"):
        gov=extra["desk_g"].close()
        add("primary_requests",month,gov['requests'])
        if extra["desk_g"].life:result_state["bonds"]=gov
    if extra.get("book"):
        result_state["life"]=extra["book"]
        add("legacy_service",month,[dict(x) for x in extra["book"]["groups"]])
    add("state_continuity",month,[dict(opening_sha256=opening_hash,closing_sha256=digest(result_state),opening_postings=0,source="prior month end")])
    track(month,tx,position,closing,opening["ROW"],gdp,dict(stats),inds,wallet,ledger.minima["ROW"],
          sum(r["carry_yen"] for r in arrears),row_unpaid,buys,terms,0)
    return result_state

def flush():
    for k,rows in TABLES.items():
        if not rows:continue
        keys=list(dict.fromkeys(key for r in rows for key in r))
        with (OUT/(PREFIX+k+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)

def execute():
    assert json.loads((OUT/(PREFIX+"preflight.json")).read_text(encoding="utf8"))["status"]=="合格"
    s,bridge=opening_state(CONFIG['Financial_Capital_Allocation_Revision'])
    write_json("execution_opening_state",s)
    add("initial_state_bridge",0,bridge)
    completed=0
    error=None
    for m in range(1,13):
        try:s=advance(s,m)
        except Exception as e:
            error=traceback.format_exc()
            print(error)
            break
        completed=m
        write_json(f"month_{m:02}_closing_state",s)
    write_json("final_closing_state",s)
    add("run_history",0,[dict(stage="6c-1",result="合格",executions=1),dict(stage="6c-2",result="実行",executions=1,completed_month=completed)])
    add("assumptions",0,[dict(key=k,value=str(v)) for k,v in CONFIG.items()])
    add("sustainability_diagnostics",0,[dict(condition="12 months",status=completed==12),
      dict(condition="industry production at least 90%",status=completed==12 and all(r["output"]>=.9*next(val(z,"month_output_yen") for z in read("industry_baseline") if z["sector"]==r["industry"]) for r in TABLES["industry_production"])),
      dict(condition="major final demand at least 90%",status=completed==12 and all(r["fill_ratio"]>=.9 for r in TABLES["final_demand"] if r["use"] in ("private_consumption","government_consumption","public_gfcf","private_gfcf_incl_housing","exports"))),
      dict(condition="all foreign payments settled",status=all(r["row_cash_shortfall_yen"]==0 for r in TABLES["monthly_macro"]))])
    write_json("validation_results",dict(preparation="合格",completed=completed,error=error,check=TABLES["sustainability_diagnostics"],after_12_executed=0))
    flush()
    print("completed",completed)
if __name__=="__main__":
    from extensions import IndustryCash
    execute()



