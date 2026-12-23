from run_capital import *
from pathlib import Path
HASH="738724484b1b8a1aed8f16fd4bf9f1246685f74471c493aa8c4a5b7a6cd0bd4b"
NAME="MVNM1000_v1.0.0_step1-3C-6d-4_rev2.zip"
REV=ROOT/NAME if (ROOT/NAME).exists() else ROOT.parents[1]/"outputs"/"step6d4_final_audit"/NAME
CFG=json.loads((ROOT/("credit_B.json" if __import__("os").getenv("MV_TERM")=="B" else "credit_config.json")).read_text(encoding="utf-8-sig"))
MAP=dict(zip((f"F{i}" for i in range(9)),("K0","K4","K4","K4","K4","K5","K6","K7","K8")))

def step(s,case,month,override=None):
    d,p,l,c=revised_settings(MAP[case],month)
    cr=dict(CFG,investment=case!="F3",working=case!="F2") if case not in ("F0","F1") else None
    if override:cr.update(override)
    return sim.advance(s,month,d,p,l,True,c,cr)

def execute(case,label=None):
    label=label or case
    folder=OUT/label
    folder.mkdir(exist_ok=False)
    sim.OUT=folder
    sim.PREFIX="step6d1_"
    sim.TABLES.clear()
    complete=0
    try:
        assert sha256(REV.read_bytes()).hexdigest()==HASH
        s,_=opening_state(True)
        with ZipFile(REV) as z:assert s==json.loads(z.read("deliverables/K0/step6d1_execution_opening_state.json"))
        save(folder/"step6d1_execution_opening_state.json",s)
        dump=save if case=="F0" else save_checkpoint
        for month in range(1,13):
            h=sim.digest(s)
            s=step(s,case,month)
            r=sim.TABLES["state_continuity"][-1]
            assert r["opening_sha256"]==h and r["closing_sha256"]==sim.digest(s)
            dump(folder/f"step6d1_month_{month:02}_closing_state.json",s)
            complete=month
        dump(folder/"step6d1_final_closing_state.json",s)
        sim.flush()
        paths=sorted(folder.glob("step6d1_*"))
        if case in ("F0","F1"):
            with ZipFile(REV) as z:
                prefix=f"deliverables/{MAP[case]}/step6d1_"
                ref={k.split("/")[-1]:z.read(k) for k in z.namelist() if k.startswith(prefix)}
            assert ref.keys()=={p.name for p in paths}
            rows=[dict(file=p.name,actual_sha256=sha256(p.read_bytes()).hexdigest(),ref_sha256=sha256(ref[p.name]).hexdigest()) for p in paths]
            assert all(x["actual_sha256"]==x["ref_sha256"] for x in rows)
            save(folder/"comparison.json",rows)
        elif label.endswith("_repeat"):
            original=OUT/case
            assert {p.name for p in paths}=={p.name for p in original.glob("step6d1_*")}
            rows=[dict(file=p.name,actual_sha256=sha256(p.read_bytes()).hexdigest(),ref_sha256=sha256((original/p.name).read_bytes()).hexdigest()) for p in paths]
            assert all(x["actual_sha256"]==x["ref_sha256"] for x in rows)
            save(folder/"comparison.json",rows)
        save(folder/"run_manifest.json",dict(case=case,label=label,months=complete,passed=True))
    except Exception:
        sim.flush()
        save(folder/"run_manifest.json",dict(case=case,label=label,months=complete,passed=False,error=traceback.format_exc()))
        raise

if __name__=="__main__":execute(*sys.argv[1:])
