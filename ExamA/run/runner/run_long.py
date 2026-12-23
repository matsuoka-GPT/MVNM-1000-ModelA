"""Stream the unchanged approved economy, validate and commit one month at a time."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import file_digest,sha256
import io
import json
import math
from pathlib import Path
import sys
import traceback
from zipfile import ZipFile

from reconcile_gdp import transaction

ENGINE_SHA="462d264fa13ffc22d34af559a4d75fb2f2d960e5e3ac7c6658ad73d6c16460cd"
AUDIT_SHA="d5aa132febe4c6f0e383455663589a1e2d0cfe5a95edc706b39a1ecf995d9692"
CASES={"L1":("FIN_BASE","H1"),"L2":("FIN_LOW","H1_LOW"),"L3":("FIN_HIGH","H1_HIGH")}


def digest(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def row_dict(r):
    return {k:str(v) for k,v in r.items() if v is not None and v!=""}


def verify_initial(z,engine,reference):
    allowed=json.loads((Path(__file__).with_name("fiscal_engine_hashes.json")).read_bytes())
    files={}
    for key in z.namelist():
        if key.startswith("engine/"):
            sub=Path(key).relative_to("engine")
            actual=digest(engine/sub)
            assert actual==allowed.get(sub.as_posix(),sha256(z.read(key)).hexdigest()),key
            files[sub.as_posix()]=actual
    for name, expected in allowed.items():
        assert digest(engine/name)==expected,name
        files[name]=expected
    return files,json.loads(z.read(reference+"/checkpoint_00.json"))


def approved_tables(z,ref):
    prefix=ref+"/step6d1_"
    result={}
    for m in z.namelist():
        if m.startswith(prefix) and m.endswith(".csv"):
            name=m[len(prefix):-4]
            grouped={}
            with z.open(m) as src:
                for row in csv.DictReader(io.TextIOWrapper(src,encoding="utf-8-sig",newline="")):
                    grouped.setdefault(int(row["month"]),[]).append(row_dict(row))
            result[name]=grouped
    return result


def finite(obj):
    if isinstance(obj,float):
        return math.isfinite(obj)
    if isinstance(obj,dict):
        return all(finite(x) for x in obj.values())
    if isinstance(obj,(list,tuple)):
        return all(finite(x) for x in obj)
    return True


def check(tables,state,begin,Ledger,sim,month):
    principal=sum(x["principal_yen"] for x in state["credit_state"]["loans"])
    assert principal>=0
    assert all(x["principal_yen"]>=0 and x["unpaid_interest_yen"]>=0 for x in state["credit_state"]["loans"])
    assert all(int(r["closing_cost_yen"])>=0 and int(r["closing_units"])>=0 for r in state["inventory"])
    assert all(float(r["price_index"])>0 for r in tables["price_adjustment"])
    assert finite(tables) and finite(state)
    people=tables["employment_people"]
    assert len({str(r["person"]) for r in people})==1000
    assert all(r["row_residual_yen"]==0 for r in tables["transaction_flow_matrix"])
    for sector in ("HH","NFC","G","BANK","CB","OFI","NPISH","ROW"):
        assert sum(r[sector] for r in tables["transaction_flow_matrix"])==0
    assert all(r["reconstruction_residual_yen"]==0 for r in tables["financial_interest_income_bridge"])
    accounts=tables["institutional_income_saving"]
    assert len(accounts)==8
    assert all(r["net_worth_residual_yen"]==r["finance_residual_yen"]==0 for r in accounts)
    g,=tables["integrated_gdp"]
    assert g["production_yen"]==g["expenditure_yen"]==g["income_yen"]
    assert g["real_production_yen"]==g["real_expenditure_yen"]
    assert g["fisim_output_yen"]==g["fisim_intermediate_use_yen"]+g["estimated_hh_final_fisim_yen"]
    stock=tables["nominal_real_gdp"][0]["current_inventory_change_yen"]
    old_va=sum(r["gross_va_yen"] for r in accounts if r["sector"]!="ROW")
    a,b=0,0
    adjustments=Counter()
    for row in tables["transaction_results"]:
        cents_a,cents_b,key=transaction(row)
        a+=cents_a
        b+=cents_b
        adjustments[key]+=cents_b-cents_a
    common=stock+g["estimated_hh_final_fisim_yen"]
    assert a+common==old_va and b+common==g["production_yen"]
    gdp_residual=g["production_yen"]-old_va-sum(adjustments.values())
    assert gdp_residual==0
    journal=Counter()
    for row in tables["journal"]:
        journal[row["tx_id"],row["sector"]]+=row["debit_yen"]-row["credit_yen"]
    assert not any(journal.values())
    opening=Ledger(begin)
    closing=Ledger(state)
    movements=Counter()
    for row in tables["journal"]:
        movements[row["sector"],row["account"]]+=row["debit_yen"]-row["credit_yen"]
    assert all(closing.b[k]-opening.b[k]==movements[k] for k in set(opening.b)|set(closing.b)|set(movements))
    return dict(month=month,institutional_va_yen=old_va,integrated_gdp_yen=g["production_yen"],
                common_inventory_current_yen=stock,common_final_fisim_yen=g["estimated_hh_final_fisim_yen"],
                gdp_bridge_residual_yen=gdp_residual,sfc_journal_residual_yen=0,stock_rollforward_residual_yen=0,
                population_residual=0,continuity_residual=0,**adjustments)


def save(path,d):
    tmp=path.with_suffix(".tmp")
    raw=(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode()
    with tmp.open("wb") as stream:
        with gzip.GzipFile(fileobj=stream,filename="",mode="wb",mtime=0,compresslevel=3) as gz:
            gz.write(raw)
    tmp.replace(path)


def run(frozen,audit,engine,out,case,resume=None,until=120):
    assert digest(frozen)==ENGINE_SHA and digest(audit)==AUDIT_SHA
    sys.path.insert(0,str(engine.resolve()))
    from structure import opening_state
    from run_fin_rev2 import checked_step,configure,run_credit,Ledger,UndefinedBankAction
    setting,reference=CASES[case]
    finance_hash=configure(setting)
    fiscal_hash=digest(engine/"fiscal_rev1.json")
    config=sha256((finance_hash+fiscal_hash).encode()).hexdigest()
    sim=run_credit.sim
    out.mkdir(parents=True,exist_ok=False)
    months=out/"months"
    months.mkdir()
    provenance=dict(case=case,setting=setting,configuration_sha256=config,engine_sha256=ENGINE_SHA,
                    audit_sha256=AUDIT_SHA,stochastic_economy=False)
    with ZipFile(frozen) as z:
        files,published_open=verify_initial(z,engine,reference)
        state,_=opening_state(True)
        assert published_open["state"]==state and published_open["config_sha256"]==finance_hash
        Ledger(state).close()
        provenance["engine_files"]=files
        provenance["fiscal_config_sha256"]=fiscal_hash
        provenance["opening_state_sha256"]=sim.digest(state)
        expected=approved_tables(z,reference)
        verified_month=0
        if resume:
            with gzip.open(resume,"rt",encoding="utf8") as f:
                last=json.load(f)
            assert last["setting"]==setting and last["config_sha256"]==config and last["engine_sha256"]==ENGINE_SHA
            state,verified_month=last["state"],last["month"]
            assert last["state_sha256"]==sim.digest(state)
            assert -Ledger(state).b["BANK","equity:net_worth"]>0
        first=verified_month+1
        last_path=months/f"{verified_month:03}.json.gz"
        save(last_path,dict(month=verified_month,state=state,state_sha256=sim.digest(state),setting=setting,
                            config_sha256=config,engine_sha256=ENGINE_SHA,tables={},validation={}))
        (out/"provenance.json").write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding="utf8")
        stop=None
        try:
            for month in range(first,until+1):
                sim.TABLES.clear()
                closing=checked_step(state,"H1",month)
                tables=dict(sim.TABLES)
                validation=check(tables,closing,state,Ledger,sim,month)
                if month<=12:
                    old=json.loads(z.read(f"{reference}/checkpoint_{month:02}.json"))["state"]
                    common=set(k for k,v in tables.items() if v) & set(k for k,v in expected.items() if month in v)
                    matched=sorted(k for k in common if list(map(row_dict,tables[k]))==expected[k][month])
                    validation["rev3_tables_identical"]=len(matched)
                    validation["legacy_comparison"]=dict(matching_tables=matched,
                        changed_tables=sorted(common-set(matched)),same_state=closing==old,
                        legacy_gdp_yen=int(expected["integrated_gdp"][month][0]["production_yen"]),
                        legacy_bank_equity_yen=next(int(r["amount_yen"]) for r in old["balance_sheet"]
                                                   if r["sector"]=="BANK" and r["side"]=="equity"))
                current=months/f"{month:03}.json.gz"
                save(current,dict(month=month,state=closing,state_sha256=sim.digest(closing),setting=setting,
                                  config_sha256=config,engine_sha256=ENGINE_SHA,tables=tables,validation=validation))
                state,verified_month,last_path=closing,month,current
                equity=-Ledger(state).b["BANK","equity:net_worth"]
                if month in (12,36,60,84,120) or equity<=0:
                    print(case,month,"BANK equity",equity,flush=True)
                if equity<=0:
                    stop=dict(kind="MODEL_BOUNDARY_REACHED",event="BANK_EQUITY_NONPOSITIVE",phase="verified_close",
                              month=month,equity_yen=equity,credit_capacity_yen=tables["credit_bank"][-1]["credit_capacity_yen"])
                    break
        except UndefinedBankAction as exc:
            stop=dict(kind="MODEL_BOUNDARY_REACHED",event="BANK_EQUITY_NONPOSITIVE",phase=exc.phase,month=month,
                      reason=str(exc),equity_yen=exc.equity,credit_capacity_yen=exc.credit_capacity)
        except Exception as exc:
            stop=dict(kind="TECHNICAL_STOP",phase="month_precommit",month=month,reason=repr(exc),
                      trace=traceback.format_exc())
        if stop is None:
            stop=dict(kind="HORIZON_COMPLETE" if until==120 else "RESUME_WINDOW_COMPLETE",month=verified_month)
        stop.update(case=case,setting=setting,first_month=first,last_valid_month=verified_month,
                    checkpoint=last_path.name,last_state_sha256=sim.digest(state))
        (out/"status.json").write_text(json.dumps(stop,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        print(json.dumps(stop,ensure_ascii=False),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("frozen","audit","engine","output"):
        p.add_argument(name,type=Path)
    p.add_argument("case",choices=CASES)
    p.add_argument("--resume",type=Path)
    p.add_argument("--until",type=int,default=120)
    a=p.parse_args()
    run(a.frozen,a.audit,a.engine,a.output,a.case,a.resume,a.until)
