"""Beginning-of-month production policy; quantities use reference-price units."""
from fractions import Fraction

def planned_quantity(capacity, previous, forecast, stock, target, speed):
    desired=max(0, forecast + target - stock)
    plan=min(capacity,max(0,round(previous+Fraction(speed)*(desired-previous))))
    return desired,plan

def shock_parts(parts, multiplier, eligible):
    return [round(n*Fraction(multiplier)) if apply else n for n,apply in zip(parts,eligible)]

def scale_input(amount,basis,plan):
    return round(Fraction(amount*plan,basis)) if basis else 0

def make_plan(basis, domestic, finished, last, settings):
    if last:
        forecasts={f:last[f]["sales"]+last[f]["funded_supply_gap"] for f in basis}
    else:
        forecasts=basis
    records={}
    for f,cap in basis.items():
        goods=f in finished
        intermediate=sum(n for (i,_),n in domestic.items() if i==f)
        if goods and last and settings.get("inventory_adjustment"):
            intermediate=last[f]["intermediate_sales"]
        target=round(intermediate*Fraction(settings["finished_coverage"])) if goods else 0
        previous=last[f]["plan"] if last else cap
        forecast=forecasts[f]
        wish,plan=planned_quantity(cap,previous,forecast,finished.get(f,0),target,settings["speed"])
        if not (last and settings.get("production_adjustment")):plan=cap
        records[f]=dict(industry=f,forecast_units=forecast,wanted_units=wish,plan_units=plan,
                        capacity_units=cap,opening_finished_units=finished.get(f,0),finished_target_units=target)
    return records
