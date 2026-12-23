from engine import ROOT,OUT,val
from structure import opening_state
import simulate as sim
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,sys,traceback,csv
from io import StringIO

base=ROOT/"MVNM1000_v1.0.0_step1-3C-6d-2.zip"
expected="22ce0ccab7dccb3e9daf0ea37282f7d104d6b4c4518fe1b5b3fdbcebca7f898e"
dynamic=json.loads((ROOT/"dynamic_config.json").read_text(encoding="utf-8-sig"))
pricing=json.loads((ROOT/"price_config.json").read_text(encoding="utf-8-sig"))
base_out=OUT
cases=tuple(f"L{i}" for i in range(9))
labor_config=json.loads((ROOT/"labor_config.json").read_text(encoding="utf-8-sig"))
mapping=dict(zip(cases,("P0","P2","P2","P2","P3","P4","P5","P6","P6")))

def labor_params(case):
    return (dict(labor_config,employment=True,wage=case in ("L3","L4","L5","L6","L7"),income=True)
            if case not in ("L0","L1") else None)

def save(path,data):
    path.write_text(json.dumps(data,sort_keys=True,ensure_ascii=False)+"\n",encoding="utf8")

def params(case,month):
    shock={"P3":"4/5","P4":"6/5","P6":"4/5","P7":"4/5"}.get(case,"1")
    m=shock if month in pricing["shock_months"] else "1"
    dyn=dict(dynamic,production_adjustment=True,inventory_adjustment=True,multiplier=m)
    price=None
    if case not in ("P0","P1"):
        active=case!="P7"
        imp=pricing["import_price"] if case in ("P5","P6","P7") and month in pricing["shock_months"] else "1"
        price=dict(pricing,mechanisms=dict.fromkeys(("demand","inventory","cost"),active),household=active,import_index=imp)
    return (None if case=="P0" else dyn),price

def compare(folder,old_case):
    rows=[]
    with ZipFile(base) as z:
        path=f"deliverables/{old_case}/"
        for target in z.namelist():
            if not target.startswith(path+"step6d1_"):continue
            f=folder/target.split("/")[-1]
            a,b=f.read_bytes(),z.read(target)
            match=json.loads(a)==json.loads(b) if f.suffix==".json" else a==b
            if f.name.endswith("household_price_response.csv") and not match:
                revised=list(csv.DictReader(StringIO(a.decode("utf-8-sig"))))
                reference=list(csv.DictReader(StringIO(b.decode("utf-8-sig"))))
                assert all(r.pop("after_income_units")==r["after_shock_units"] for r in revised)
                match=revised==reference
            rows.append(dict(artifact=f.name,match=match))
    save(folder/"regression.json",rows)
    assert len(rows)>=42 and all(r["match"] for r in rows)
    return len(rows)

def execute(case,label=None):
    label=label or case
    dest=base_out/label
    dest.mkdir(exist_ok=False)
    sim.OUT=dest;sim.PREFIX="step6d1_";sim.TABLES.clear()
    assert sha256(base.read_bytes()).hexdigest()==expected
    state,_=opening_state(True)
    with ZipFile(base) as z:
        assert state==json.loads(z.read("deliverables/P0/step6d1_execution_opening_state.json"))
    initial=sim.digest(state)
    save(dest/"step6d1_execution_opening_state.json",state)
    completed=0
    try:
        for month in range(1,13):
            dyn,price=params(mapping[case],month)
            state=sim.advance(state,month,dyn,price,labor_params(case),True)
            save(dest/f"step6d1_month_{month:02}_closing_state.json",state)
            completed=month
        save(dest/"step6d1_final_closing_state.json",state)
        sim.flush()
        compared=0
        if case in ("L0","L1"):compared=compare(dest,mapping[case])
        if label=="L3_repeat":
            rows=[dict(artifact=f.name,match=f.read_bytes()==(base_out/"L3"/f.name).read_bytes()) for f in sorted(dest.glob("step6d1_*"))]
            save(dest/"repeat.json",rows)
            assert all(r["match"] for r in rows)
            compared=len(rows)
    except Exception:
        sim.flush()
        save(dest/"run_manifest.json",dict(case=label,completed=completed,status="不合格",error=traceback.format_exc()))
        raise
    save(dest/"run_manifest.json",dict(case=label,completed=completed,status="合格",opening_sha256=initial,compared=compared))
    print(label,completed,compared,flush=True)

if __name__=="__main__":
    arg=sys.argv[1]
    if arg=="regression":
        for case in cases[:2]:execute(case)
    elif arg=="integration":
        assert all(json.loads((base_out/c/"run_manifest.json").read_text())["status"]=="合格" for c in cases[:2])
        for case in cases[2:]:execute(case)
        execute("L3","L3_repeat")
    else:execute(arg,sys.argv[2] if len(sys.argv)>2 else None)
