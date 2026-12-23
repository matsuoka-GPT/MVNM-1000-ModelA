from engine import *

DEPRECIABLE=("housing","buildings_structures","equipment","defence","biological_resources","intellectual_property")
FINANCE=("CB","BANK","OFI")

def input_kind(supplier):
    if supplier in ("F0","F1"):return "T2"
    if supplier=="F2":return "T3"
    if supplier=="F6":return "T4"
    return "T1"

@lru_cache(None)
def financial_weights():
    s=load_workbook(IN/"2024ss62_jp.xlsx",read_only=True,data_only=True)
    try:
        row=next(s["平成２７"].iter_rows(min_row=77,max_row=77,values_only=True))
        assert row[0]=="9.合計"
        weights=dict(CB=quant(row[1]),BANK=quant(row[2]),OFI=sum(quant(v) for v in row[3:10]))
        assert sum(weights.values())==quant(row[10])
        return weights
    finally:s.close()

def opening_state(reallocate_capital):
    bs=ref("opening_balance_sheet")
    bridge=[]
    if reallocate_capital:
        for asset in DEPRECIABLE+("land","other_natural_assets","inventory"):
            lines=[r for r in bs if r["sector"] in FINANCE and r["side"]=="nonfinancial_asset" and r["item"]==asset]
            amounts=spread(sum(val(r) for r in lines),financial_weights())
            for r in lines:
                p=r["sector"];old=val(r);new=amounts[p]
                bridge.append(dict(sector=p,asset=asset,old_yen=old,revised_yen=new,delta_yen=new-old))
                r["amount_yen"]=str(new)
        for p in FINANCE:
            line=next(r for r in bs if r["sector"]==p and r["side"]=="equity")
            old=val(line);delta=sum(r["delta_yen"] for r in bridge if r["sector"]==p)
            line["amount_yen"]=str(old+delta)
    inventory=[dict(industry=r["industry"],product=r["product_group"],
                   type="finished" if r["inventory_type"]=="finished_goods" else r["inventory_type"],
                   closing_units=val(r,"opening_yen"),closing_cost_yen=val(r,"opening_yen"))
               for r in ref("initial_inventory") if r["inventory_type"]!="finished_goods" or r["industry"] in ("F0","F1")]
    claims=ref("financial_counterpart_matrix")
    total=next(val(r,"opening_yen") for r in claims if (r["instrument_id"],r["holder"],r["issuer"])==("bank_transaction_deposit","NFC","BANK"))
    weights={r["industry"]:val(r,"cash_deposits_yen") for r in ref("industry_initial_stocks")}
    state=dict(balance_sheet=bs,financial=claims,inventory=inventory,
               industry_liquidity=[dict(industry=f,closing_yen=n) for f,n in spread(total,weights).items()],
               arrears=[],open_orders=[])
    Ledger(state).close()
    return state,bridge

def revised_plan(source, institution=False, financial=False):
    weights={r["industry"]:val(r,"fixed_assets_nfc_proxy_yen") for r in ref("industry_initial_stocks")}
    result=[]
    bridge=[]
    for t in source:
        parts=[t]
        if (institution and t["payer"]==t["recipient"]=="NFC" and t["item"]=="private_gfcf_incl_housing"
                and t["supply_industry"] and not t["buying_industry"] and t["settlement"]=="memo"):
            parts=[dict(t,buying_industry=buyer,settlement="memo" if buyer==t["supply_industry"] else "cash",
                        amount_yen=n,data_class="C") for buyer,n in spread(val(t),weights).items() if n]
        if financial and t["payer"]=="BANK" and t["gdp_component"]=="cfc":
            parts=[dict(t,payer=p,recipient=p,amount_yen=n,data_class="C")
                   for p,n in spread(val(t),financial_weights()).items() if n]
        if parts!=[t]:
            assert sum(val(p) for p in parts)==val(t)
            for i,p in enumerate(parts,1):
                p.update(tx_id=t["tx_id"]+"-"+str(i),parent_tx_id=t["tx_id"],
                         source=t["source"]+"; rev2: NFC productive fixed assets for investor industry" if institution and t["category"]=="capital"
                         else t["source"]+"; rev2: aligned corrected FIN stock proxy for CFC")
                bridge.append(dict(parent_tx_id=t["tx_id"],child_tx_id=p["tx_id"],item=p["item"],payer=p["payer"],
                    recipient=p["recipient"],buyer=p["buying_industry"],supplier=p["supply_industry"],amount_yen=val(p),
                    original_yen=val(t),basis=p["source"],settlement=p["settlement"]))
        result.extend(parts)
    return result,bridge
