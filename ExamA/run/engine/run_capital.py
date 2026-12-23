"""Run one 6d-4 scenario, or staged equivalence and scenario suites."""
from engine import ROOT, OUT, val
from structure import opening_state
from run_labor import params, labor_params, labor_config
from zipfile import ZipFile
from hashlib import sha256
import simulate as sim
import csv, json, sys, traceback

SOURCE_HASH="a9d101bcdc31377bcb7f1b8522330eecc1eb9206a0ccb1eb8f0f2c19befd1618"
AUDIT_HASH="d1df48de72129b0a90e3cb6ff7f10ad9522bada64c7079bbd36b642e348eb448"
SOURCE_NAME="MVNM1000_v1.0.0_step1-3C-6d-3.zip"
CASES={"K0":"L0","K1":"L3","K2":"L3","K3":"L3","K4":"L3","K5":"L4","K6":"L5","K7":"L6","K8":"L7"}
PRICE_CASE={"L0":"P0","L3":"P2","L4":"P3","L5":"P4","L6":"P5","L7":"P6"}
CAPITAL=json.loads((ROOT/"capital_config.json").read_text(encoding="utf-8-sig"))

def source_path():
    packaged=ROOT/SOURCE_NAME
    return packaged if packaged.exists() else ROOT.parents[1]/"outputs"/"step6d3"/SOURCE_NAME

def settings(case, month):
    legacy=CASES[case]
    dyn,price=params(PRICE_CASE[legacy],month)
    cfg=None if case in ("K0","K1") else dict(CAPITAL,replacement=case!="K2",expansion=case not in ("K2","K3"))
    return dyn,price,labor_params(legacy),cfg

def revised_settings(case, month):
    dyn,price,labor,cfg=settings(case,month)
    if cfg is not None and (cfg["replacement"] or cfg["expansion"]):
        cfg=dict(cfg,audit_A=True,audit_B=cfg["expansion"],expectation_continuous=cfg["expansion"],audit_D=True,audit_E=True,
                 forecast_hire_speed=labor_config["hire_speed"],forecast_separation_speed=labor_config["separation_speed"],
                 forecast_low_months=labor_config["low_months"])
    return dyn,price,labor,cfg

def advance(state,case,month):
    dyn,price,labor,cfg=revised_settings(case,month)
    return sim.advance(state,month,dyn,price,labor,True,cfg)

def save(path,val):
    path.write_text(json.dumps(val,ensure_ascii=False,sort_keys=True)+"\n",encoding="utf8")

def save_checkpoint(path,state):
    # The wage apportionment tie-break follows roster insertion order.
    path.write_text(json.dumps(state,ensure_ascii=False)+"\n",encoding="utf8")

def run(case,label=None):
    label=label or case
    folder=OUT/label
    folder.mkdir(exist_ok=False)
    sim.OUT=folder
    sim.PREFIX="step6d1_"
    sim.TABLES.clear()
    source=source_path()
    done=0
    try:
        assert sha256(source.read_bytes()).hexdigest()==SOURCE_HASH
        state,_=opening_state(True)
        with ZipFile(source) as z:
            opening=json.loads(z.read("deliverables/L0/step6d1_execution_opening_state.json"))
        assert state==opening
        save(folder/"step6d1_execution_opening_state.json",state)
        for month in range(1,13):
            previous=sim.digest(state)
            state=advance(state,case,month)
            trace=sim.TABLES["state_continuity"][-1]
            assert trace["opening_sha256"]==previous and trace["closing_sha256"]==sim.digest(state)
            (save_checkpoint if case in ("K4","K5","K6","K7","K8") else save)(
                folder/f"step6d1_month_{month:02}_closing_state.json",state)
            done=month
        (save_checkpoint if case in ("K4","K5","K6","K7","K8") else save)(folder/"step6d1_final_closing_state.json",state)
        sim.flush()
        paths=sorted(folder.glob("step6d1_*"))
        if case in ("K0","K1"):
            with ZipFile(source) as z:
                base=f"deliverables/{CASES[case]}/"
                official={name.split("/")[-1]:z.read(name) for name in z.namelist() if name.startswith(base+"step6d1_")}
            assert set(official)=={p.name for p in paths}
            comparison=[dict(file=p.name,matching=p.read_bytes()==official[p.name]) for p in paths]
            save(folder/"comparison.json",comparison)
            assert all(r["matching"] for r in comparison),[r for r in comparison if not r["matching"]]
        elif label.endswith("_repeat"):
            assert {p.name for p in paths}=={p.name for p in (OUT/case).glob("step6d1_*")}
            comparison=[dict(file=p.name,matching=p.read_bytes()==(OUT/case/p.name).read_bytes()) for p in paths]
            save(folder/"comparison.json",comparison)
            assert all(r["matching"] for r in comparison)
        save(folder/"run_manifest.json",dict(case=case,label=label,months=done,passed=True))
    except Exception:
        sim.flush()
        save(folder/"run_manifest.json",dict(case=case,label=label,months=done,passed=False,error=traceback.format_exc()))
        raise
    print(label,done,flush=True)

if __name__=="__main__":
    run(*sys.argv[1:])

