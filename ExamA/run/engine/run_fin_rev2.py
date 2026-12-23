"""Run frozen finance scenarios on the approved short-run engine."""
from hashlib import sha256
from pathlib import Path
import argparse
import json

import run_credit
from engine import Ledger, S, ref
from financial_reconstruction import configure, rebuild
from structure import opening_state
from model_boundary import UndefinedBankAction

CASES = dict(H0="F0", H1="F4", H2="F5", H3="F6", H4="F7", H5="F8", OFF="F1", EQUIPMENT="F2", WORKING="F3")


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def checked_step(state, case, month):
    before = run_credit.sim.digest(state)
    result = run_credit.step(state, CASES[case], month)
    tables = run_credit.sim.TABLES
    continuity = tables["state_continuity"][-1]
    assert continuity["opening_sha256"] == before
    assert continuity["closing_sha256"] == run_credit.sim.digest(result)
    Ledger(result).close()
    people = tables["employment_people"][-1000:]
    assert len(people) == 1000 and len({r["household"] for r in people}) == 450
    assert sum(r["employment_state"] in ("employee", "other_employed", "unemployed") for r in people) == 519
    return result


def run(case, setting, folder, months, resume=None):
    config_hash = configure(setting)
    folder.mkdir(parents=True, exist_ok=False)
    engine = run_credit.sim
    engine.TABLES.clear()
    engine.OUT = folder
    engine.PREFIX = "step6d1_"
    metadata = dict(case=case, setting=setting, config_sha256=config_hash)
    if resume is None:
        state, _ = opening_state(True)
        first = 1
    else:
        saved = json.loads(resume.read_bytes())
        if any(saved[key] != value for key, value in metadata.items()):
            raise ValueError("Checkpoint case or financial configuration mismatch")
        state, first = saved["state"], saved["month"] + 1
    _, mapping = rebuild(ref("monthly_transaction_plan"), ref("financial_counterpart_matrix"))
    write(folder / "template_replacements.json", mapping)
    last_checkpoint = resume
    if last_checkpoint is None:
        last_checkpoint = folder / "checkpoint_00.json"
        run_credit.save_checkpoint(last_checkpoint, dict(metadata, month=0, state=state))
    complete = first - 1
    event = None
    try:
        for month in range(first, first + months):
            sizes = {k: len(v) for k, v in engine.TABLES.items()}
            try:
                state = checked_step(state, case, month)
            except UndefinedBankAction as error:
                for key, values in engine.TABLES.items():
                    del values[sizes.get(key, 0):]
                event = dict(event="BANK_EQUITY_NONPOSITIVE", status="MODEL_BOUNDARY_REACHED",
                             phase=error.phase, bank_equity_yen=error.equity, month=month,
                             reason=str(error), bank_credit_capacity_yen=error.credit_capacity,
                             last_valid_checkpoint=last_checkpoint.name,
                             unfinished="committed payment and remaining monthly operations",
                             accounting="previous close verified; current month uncommitted")
                break
            complete = month
            last_checkpoint = folder / f"checkpoint_{month:02}.json"
            run_credit.save_checkpoint(last_checkpoint,
                                       dict(metadata, month=month, state=state))
            bank = -Ledger(state).b["BANK", "equity:net_worth"]
            if bank <= 0:
                event = dict(event="BANK_EQUITY_NONPOSITIVE", status="MODEL_BOUNDARY_REACHED",
                             bank_equity_yen=bank, month=month, phase="verified_close",last_valid_checkpoint=last_checkpoint.name,accounting="validated")
                break
        write(folder / "status.json", dict(metadata, completed_through=complete, boundary=event, passed=True))
    except Exception as error:
        write(folder / "status.json", dict(metadata, completed_through=complete, passed=False, error=repr(error)))
        raise
    finally:
        engine.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=tuple(CASES))
    parser.add_argument("setting", choices=("FIN_BASE", "FIN_LOW", "FIN_HIGH"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--months", type=int, default=12, choices=range(1, 13))
    parser.add_argument("--resume", type=Path)
    args = parser.parse_args()
    run(args.case, args.setting, args.folder.resolve(), args.months, args.resume)
