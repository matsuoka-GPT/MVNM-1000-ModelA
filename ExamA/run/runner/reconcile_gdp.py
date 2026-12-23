"""Reconcile frozen GDP reports without importing the economy engine."""
from collections import Counter, defaultdict
import csv
import hashlib
import io
from pathlib import Path
import sys
from zipfile import ZipFile

PREFIX="step6d6_rev3_"
EXPECTED="462d264fa13ffc22d34af559a4d75fb2f2d960e5e3ac7c6658ad73d6c16460cd"
CURRENT={"cash","accrual","credit_interest_cash","credit_interest_accrued"}


def records(z,path):
    if path not in z.namelist():
        return []
    return list(csv.DictReader(io.StringIO(z.read(path).decode("utf-8-sig"))))


def emit(out,name,data):
    with (out/(PREFIX+name+".csv")).open("w", newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def amount(row,key="amount_yen"):
    return int(row.get(key) or 0)


def transaction(t):
    p,q=t["payer"],t["recipient"]
    n=amount(t)
    k=t["item"]
    side=t["settlement"]
    cell=t["io_cell"].split("/")
    root, tag=cell[0],cell[-1]
    capital=t["category"]=="capital" and bool(root) and k not in ("inventory_border_purchase","inventory_import_tax")
    if k.startswith("FISIM_") or k.startswith("capital_transfer") or t["gdp_component"]=="cfc":
        a=0
    elif capital:
        a=n if (q if side in CURRENT else p)!="ROW" else 0
    elif side not in CURRENT or t["instrument"]:
        a=n if side=="memo" and p==q!="ROW" and root=="Y" and tag not in ("tax_month_yen","import_tax_month_yen") else 0
    elif (t["gdp_component"] in ("compensation","domestic_tax","subsidy") and not k.startswith("import_tax")) or any(x in k for x in ("interest","property_income","dividend","external_wages")):
        a=0
    elif root in ("D","M") or k.startswith("inventory_"):
        a=n*(int(q!="ROW")-int(p!="ROW"))
    elif root=="Y":
        a=n*(int(q!="ROW")-(int(p!="ROW") if cell[2]=="exports" else 0))
    else:
        a=0
    if k.startswith("FISIM_"):
        b=0
    else:
        b=n*(int(root=="D" or root=="Y" and tag=="domestic_month_yen")
             -int(root in ("D","M"))+int(tag in ("tax_month_yen","import_tax_month_yen")))
    if tag in ("tax_month_yen","import_tax_month_yen") or k=="inventory_import_tax":
        group="product_tax"
    elif k=="inventory_border_purchase":
        group="stock_acquisition"
    elif k.startswith("FISIM_"):
        group="fisim_replacement"
    elif side=="memo":
        group="imputation"
    elif "ROW" in (p,q):
        group="external_scope"
    else:
        group="other_classified_transaction"
    return a,b,group


def main(archive,out):
    out.mkdir(parents=True,exist_ok=True)
    with archive.open("rb") as stream:
        assert hashlib.file_digest(stream,"sha256").hexdigest()==EXPECTED
    evidence, bridge=[],[]
    with ZipFile(archive) as z:
        for folder in sorted({p.split("/")[0] for p in z.namelist() if p.endswith("/step6d1_integrated_gdp.csv")},key=lambda p:(p!="H1",p)):
            get=lambda name:records(z,f"{folder}/step6d1_{name}.csv")
            sectors=defaultdict(int)
            for r in get("institutional_income_saving"):
                if r["sector"]!="ROW":
                    sectors[r["month"]]+=amount(r,"gross_va_yen")
            value={r["month"]:r for r in get("nominal_real_gdp")}
            macro={r["month"]:r for r in get("monthly_macro")}
            a_tx,b_tx,changes=Counter(),Counter(),defaultdict(Counter)
            for t in get("transaction_results"):
                a,b,key=transaction(t)
                m=t["month"]
                a_tx[m]+=a
                b_tx[m]+=b
                if a!=b:
                    changes[m][key]+=b-a
                    evidence.append(dict(case=folder,month=m,source=t["tx_id"],template=t["reference_tx_id"],
                                         item=t["item"],cell=t["io_cell"],payer=t["payer"],recipient=t["recipient"],
                                         allocation=key,booked_transaction_yen=amount(t),
                                         institutional_va_yen=a,io_production_contribution_yen=b,delta_yen=b-a))
            for r in get("integrated_gdp"):
                m=r["month"]
                inventory=amount(value.get(m,macro[m]),"current_inventory_change_yen" if m in value else "inventory")
                fisim=amount(r,"estimated_hh_final_fisim_yen")
                assert amount(r,"fisim_output_yen")==amount(r,"fisim_intermediate_use_yen")+fisim
                reproduced_a=a_tx[m]+inventory+fisim
                reproduced_b=b_tx[m]+inventory+fisim
                original=amount(r,"production_yen")
                assert original==amount(r,"income_yen")==amount(r,"expenditure_yen")
                assert m in sectors
                adjusted=sectors[m]+sum(changes[m].values())
                bridge.append(dict(case=folder,month=m,institutional_va_yen=sectors[m],
                    **{k+"_adjustment_yen":changes[m][k] for k in ("product_tax","stock_acquisition","imputation","fisim_replacement","external_scope","other_classified_transaction")},
                    common_inventory_yen=inventory, common_fisim_net_yen=fisim,adjusted_institutional_gdp_yen=adjusted,
                    integrated_gdp_yen=original,route_a_verification_yen=reproduced_a-sectors[m],
                    route_b_verification_yen=reproduced_b-original,final_residual_yen=original-adjusted))
    emit(out,"final_gdp_scope_bridge",bridge)
    emit(out,"final_gdp_adjustment_sources",evidence)
    for key in ("route_a_verification_yen","route_b_verification_yen","final_residual_yen"):
        print(key,Counter((r["case"],r[key]) for r in bridge if r[key]).most_common(16))
    print(len(bridge),len(evidence))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
