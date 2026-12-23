"""NFC productive capital satellite and funded investment orders."""
from engine import F, ref, val, spread, quarter, nonfinancial
from price_policy import invoice, quantity
from collections import Counter
from fractions import Fraction
from copy import deepcopy

ASSETS = ("buildings_structures", "equipment", "intellectual_property", "biological_resources", "defence")
PRIVATE = "private_gfcf_incl_housing"

def market_investment(row):
    return row["payer"] == "NFC" and row["category"] == "capital" and row["io_cell"].startswith("Y/") and row["io_cell"].split("/")[2] == PRIVATE and row["item"] != "housing_investment"

def eligible(row, cfg):
    return market_investment(row) and row["io_cell"].split("/")[1] in cfg["equipment_suppliers"]

def initial(state):
    stocks = ref("industry_initial_stocks")
    weights = {r["industry"]: val(r, "fixed_assets_nfc_proxy_yen") for r in stocks}
    allocations = {a: spread(sum(val(r) for r in state["balance_sheet"] if
                   (r["sector"], r["side"], r["item"]) == ("NFC", "nonfinancial_asset", a)), weights) for a in ASSETS}
    book = {f: {a: allocations[a][f] for a in ASSETS} for f in F}
    return {f: dict(book=book[f], active=sum(book[f].values()), initial=sum(book[f].values()),
                    pipeline=[], low_supply=0, signals={}, backlog=0, orders={}) for f in F}

def open_capital(state, basis, cfg, month):
    capital = deepcopy(state["capital_state"]) if "capital_state" in state else initial(state)
    rows = {}
    for f, s in capital.items():
        opening = s["active"]
        pending_before = sum(x["units"] for x in s["pipeline"])
        activated = sum(x["units"] for x in s["pipeline"] if x["ready_month"] <= month)
        s["pipeline"] = [x for x in s["pipeline"] if x["ready_month"] > month]
        s["active"] += activated
        productivity = Fraction(basis[f], s["initial"]) * Fraction(cfg["productivity_multiplier"])
        rows[f] = dict(industry=f, opening_book_yen=sum(s["book"].values()), opening_active_units=opening,
            opening_pipeline_units=pending_before, activation_units=activated, active_units=s["active"],
            capital_productivity=float(productivity), fixed_capacity_units=int(s["active"] * productivity))
    return capital, rows

# Decisions only. The original SNA entries stay in the ledger.
import os
REV5 = os.environ.get("MV_REV5", "Y0")

def nfc_result(tx, rows):
    """Purchase-basis operating proxy. Use the owner's satellite depreciation once."""
    net = {f: -r.get("nominal_depreciation_yen", 0) for f, r in rows.items()}
    for t in tx:
        p, s = t["payer"], t["recipient"]
        cells = t["io_cell"].split("/")
        g, f = t["gdp_component"], t["buying_industry"]
        n = val(t)
        if len(cells) >= 3:
            kind, product, buyer = cells[:3]
            if s == "NFC" and product in net and (kind == "D" or
                    (kind == "Y" and cells[-1] == "domestic_month_yen")):
                net[product] += n
            if p == "NFC" and kind in ("D", "M") and buyer in net:
                net[buyer] -= n
        if f in net:
            if p == "NFC" and g in ("compensation", "domestic_tax"):
                net[f] -= n
            if s == "NFC" and g == "subsidy":
                net[f] += n
    return net

def investment_decision(s, capacity, basis, old, cfg, forecast=None, retained=0):
    signal = s["signals"]
    effective = signal.get("effective_demand_units", basis)
    wanted = signal.get("wanted_units", basis)
    intended = min(effective, wanted)
    desired = round(Fraction(intended * s["initial"], basis))
    pending = sum(x["units"] for x in s["pipeline"])
    old_orders = sum(s["orders"].values())
    estimate = signal.get("operating_and_mixed_yen")
    replacement = round(Fraction(signal.get("depreciation_units", old) + s["backlog"])
                        * Fraction(cfg["replacement_response"]) * min(Fraction(1), Fraction(intended, max(1, capacity))))
    if cfg.get("audit_A"):
        # At closing, backlog already includes the preceding wear net of delivered assets.
        # Estimate the coming period's new wear separately and deduct only still-future legacy deliveries.
        gross = old + s["backlog"]
        replacement = round(max(0,gross-retained) * Fraction(cfg["replacement_response"])
                            * min(Fraction(1),Fraction(intended,max(1,capacity))))
    # Use funded demand even while capacity is binding. Preserve gross pressure even when profit is low.
    expansion = max(0, desired - s["active"] - pending)
    if cfg["expansion"] and intended > capacity:
        s["low_supply"] += 1
    else:
        s["low_supply"] = 0
    replace_plan = replacement if cfg["replacement"] and (REV5 in ("Y1", "Y3") or estimate is None or estimate >= 0) else 0
    raw_expansion = expansion
    if cfg.get("audit_A"):
        expansion = max(0, expansion - replace_plan - retained)
    if forecast is not None and cfg.get("audit_B"):
        supported = (forecast["forecast_labor_units"] * s["initial"])//basis
        expansion = min(expansion,max(0,supported-s["active"]-pending-replace_plan-retained))
    expansion_plan = round(expansion * Fraction(cfg["expansion_response"]) * Fraction(cfg["investment_speed"])) if (
        cfg["expansion"] and s["low_supply"] >= cfg["expansion_persistence_months"] and
        (estimate is None or estimate > 0)) else 0
    # Reconfirm existing unfilled orders against this month's demand. They are not debt.
    requested = replace_plan + expansion_plan
    return dict(observed_effective_demand_units=effective, observed_wanted_units=wanted,
        observed_actual_units=signal.get("actual_units", basis), operating_and_mixed_proxy_yen=estimate,
        desired_capital_units=desired, prior_unfilled_order_units=old_orders,
        confirmed_pending_activation_units=pending, requested_replacement_units=replacement,
        requested_expansion_units=expansion, replacement_plan_units=replace_plan,
        **(dict(opening_update_backlog_units=s["backlog"], new_wear_estimate_units=old,
                gross_replacement_need_units=old+s["backlog"], retained_delivery_estimate_units=retained,
                gross_expansion_before_coordination_units=raw_expansion, **(forecast or {}))
           if cfg.get("audit_A") or cfg.get("audit_B") else {}),
        expansion_plan_units=expansion_plan, order_request_units=requested,
        pressure_months=s["low_supply"], canceled_prior_units=max(0,old_orders-requested))

def project_labor(state, capital, basis, opening_cash, expense, cfg):
    """Two installation-period hiring opportunities, without editing the actual roster."""
    from labor_policy import setup
    from collections import Counter
    labor = setup()
    previous = state.get("labor_state",{})
    counts = Counter(tuple(job) for job in previous.get("jobs",{}).values())
    available = len(previous.get("unemployment",{})) if previous else 18
    horizon = max(cfg["activation_months"].values())
    requests = {}
    result = {}
    for f,s in capital.items():
        base_n = labor["pools"][f]["NFC"]
        n = counts[f,"NFC"] if previous else base_n
        fixed_workers = sum(labor["pools"][f].values())-base_n+labor["other"][f]
        headcount = sum(labor["pools"][f].values())+labor["other"][f]
        sig=s["signals"]
        intended=min(sig.get("effective_demand_units",basis[f]),sig.get("wanted_units",basis[f]))
        # Project the total job need at fixed physical productivity, less fixed non-NFC jobs.
        desired = max(0,Fraction(intended*headcount,basis[f])-fixed_workers)
        carry = max(0,Fraction(previous.get("remainder",{}).get(f,"0")))
        target_gap = max(0,desired-n)
        unit_rate = Fraction(labor["wages"][f,"NFC"],base_n) * Fraction(previous.get("index",{}).get(f,"1"))
        room = max(0,opening_cash[f]-expense[f])
        # Reserve existing expenses first, then test prospective hires at the known wage.
        wage_room = int(Fraction(room,max(1,round(unit_rate))*horizon))
        effort = carry + Fraction(cfg["forecast_hire_speed"])*horizon*target_gap if target_gap else Fraction(0)
        wanted = min(effort,target_gap) if cfg.get("expectation_continuous") else int(effort)
        # Respect the persistent low-demand signal when projecting existing-job reductions.
        lost = int(max(0,n-desired)*Fraction(cfg["forecast_separation_speed"])*horizon) if (
               previous.get("low",{}).get(f,0)>=cfg["forecast_low_months"] and desired<n) else 0
        requests[f] = min(wanted,wage_room)
        result[f]=dict(potential_extra_workers=float(target_gap), current_labor_units=basis[f]*(n+fixed_workers)//headcount,
            projected_separations=lost, forecast_hire_requests=float(wanted) if cfg.get("expectation_continuous") else wanted, forecast_salary_limit_workers=wage_room,
            prior_market_workers=n, fixed_workers=fixed_workers, base_all_workers=headcount,
            available_unemployed=available, installation_forecast_months=horizon)
    if cfg.get("expectation_continuous"):
        requested=sum(requests.values())
        ratio=min(Fraction(1),Fraction(available,requested)) if requested else 0
        assigned={f:n*ratio for f,n in requests.items()}
    else:
        assigned=spread(min(sum(requests.values()),available),requests)
    for f,r in result.items():
        r["forecast_hires"]=float(assigned[f]) if cfg.get("expectation_continuous") else assigned[f]
        workers=r["prior_market_workers"]+r["fixed_workers"]+assigned[f]-r["projected_separations"]
        r["forecast_labor_units"]=max(0,basis[f]*workers//r["base_all_workers"])
    assert sum(assigned.values())<=available
    return result

def plan_orders(capital, rows, basis, source, templates, price, state, cfg):
    """Reweight existing capex supply legs. Splitting assigns each buyer a unique wallet."""
    if not (cfg["replacement"] or cfg["expansion"]):
        return {}
    selected = {cid: [t for t in group if eligible(t, cfg)] for cid, group in templates.items()}
    selected = {cid: group for cid, group in selected.items() if group}
    groups = {}
    for cid, group in selected.items():
        keep = [t for t in templates[cid] if not eligible(t,cfg)]
        # Reconstruct intra-NFC supplier totals prior to the legacy investor split.
        combined = {}
        for t in group:
            key = t["parent_tx_id"] if t.get("parent_tx_id") else t["tx_id"]
            if key not in combined:
                combined[key] = dict(t, amount_yen=0)
            combined[key]["amount_yen"] += val(t)
        legs = list(combined.values())
        for template in legs:
            for f in F:
                copied = dict(template, tx_id=template["tx_id"]+"-K-"+f, buying_industry=f, capital_order=True)
                if copied["recipient"] == "NFC":
                    copied["settlement"] = "memo" if copied["supply_industry"] == f else "cash"
                keep.append(copied)
                groups[copied["tx_id"]] = copied
        templates[cid] = keep
    if reserve18:
        source18.clear()
        source18.update((t['tx_id'],t) for t in source)
        initial18=expense18(source)
    source_depr = Counter()
    known = Counter()
    for t in source:
        if t["payer"] == "NFC" and t["buying_industry"] in F:
            if t["gdp_component"] == "cfc":
                source_depr[t["buying_industry"]] += val(t)
            elif t["settlement"]=="cash" and t["recipient"]!="NFC" and (not t["io_cell"] or t["io_cell"].startswith("VA/")):
                known[t["buying_industry"]] += val(t)
    opening = {r["industry"]:val(r,"closing_yen") for r in state["industry_liquidity"]}
    expenses = {r["industry"]:val(r,"main_expense_proxy_yen") for r in ref("industry_initial_stocks")}
    orders = {}
    forecasts = project_labor(state,capital,basis,opening,expenses,cfg) if cfg.get("audit_B") else {}
    proxy={f:s["initial"] for f,s in capital.items()}
    retained = Counter()
    for t in source:
        if market_investment(t) and not eligible(t,cfg):
            f=t["buying_industry"]
            retained.update({f:val(t)} if f in F else spread(val(t),proxy))
    replaced = sum(val(t) for t in source if eligible(t,cfg))
    for f, s in capital.items():
        row = rows[f]
        depreciation=s["signals"].get("depreciation_units",source_depr[f])
        depreciation=forecast.get(f,depreciation)
        credit=min(retained[f],s["signals"].get("retained_delivered_units",retained[f]))
        row.update(investment_decision(s,row["fixed_capacity_units"],basis[f],depreciation,cfg,forecasts.get(f),credit))
        if cfg.get("audit_A"):
            row["legacy_scope_replaced_units_proxy"]=spread(replaced,proxy)[f]
        reserve = round(Fraction(cfg["operating_reserve_months"]) * expenses[f])
        if reserve18:
            base18=initial18[f]['need']
            row.update(fixed18=reserve,base18=base18)
            reserve=target18(base18,[h[f]['need'] for h in history18],reserve18['window'],cfg['operating_reserve_months'])
        committed = known[f]
        funds = max(0,opening[f]-max(reserve,committed))
        weights = {key:val(t) for key,t in groups.items() if t["buying_industry"]==f}
        def quantities(n):
            return spread(n,weights)
        def cost(parts):
            return sum(invoice(q,price(groups[k]))+4 for k,q in parts.items() if q)
        if reserve18:
            row.update(renew18=cost(quantities(row['replacement_plan_units'])),flex18=reserve18['flex'])
        requested = row["order_request_units"]
        low,high = 0,requested
        while low<high:
            mid=(low+high+1)//2
            if cost(quantities(mid))<=funds:
                low=mid
            else:
                high=mid-1
        parts=quantities(low)
        orders.update(parts)
        row.update(opening_cash_yen=opening[f],confirmed_payments_proxy_yen=committed,operating_reserve_yen=reserve,
            available_investment_yen=funds,requested_budget_yen=cost(quantities(requested)),committed_budget_yen=cost(parts),
            ordered_units=low,funding_unexecuted_units=requested-low, funding_unexecuted_yen=cost(quantities(requested))-cost(parts))
        s["orders"]={}
    return orders

def fund_equipment(requested, funds, schedule, price):
    weights={t["tx_id"]:val(t) for t in schedule}
    index={t["tx_id"]:price(t) for t in schedule}
    def cost(parts):
        return sum(invoice(q,index[k])+4 for k,q in parts.items() if q)
    low,high=0,requested
    while low<high:
        mid=(low+high+1)//2
        if cost(spread(mid,weights))<=funds:low=mid
        else:high=mid-1
    parts=spread(low,weights)
    spent=cost(parts)
    return parts,dict(available_investment_yen=funds,committed_budget_yen=spent,ordered_units=low,
                      funding_unexecuted_units=requested-low,funding_unexecuted_yen=cost(spread(requested,weights))-spent)

def allocated_legs(templates, cid, k, orders):
    """Preserve legacy non-replaced amounts, then add funded buyer-specific demand."""
    rows=templates.get(cid,[])
    if not any(t.get("capital_order") for t in rows):
        return None
    ordinary=[t for t in rows if not t.get("capital_order")]
    # Baseline source legs already sum to the aggregate source cell before replacement.
    ordinary_share=spread(quarter(sum(val(t) for t in ordinary),k), {t["tx_id"]:val(t) for t in ordinary})
    return [quarter(orders[t["tx_id"]],k) if t.get("capital_order") else ordinary_share[t["tx_id"]] for t in rows]

def close_capital(capital, rows, tx, ledger, state, industry, planning, feedback, month, cfg, orders, templates, cash):
    """Roll the satellite from the exact existing asset postings and physical deliveries."""
    deliveries = []
    depreciation=[t for t in tx if t["payer"]=="NFC" and t["gdp_component"]=="cfc"]
    if depreciation:
        combined=dict(depreciation[0],amount_yen=sum(val(t) for t in depreciation))
        for (_,asset), change in nonfinancial(combined,ledger.opening).items():
            if asset not in ASSETS:
                continue
            allocation=spread(-change,{f:s["book"][asset] for f,s in capital.items()})
            for f,n in allocation.items():
                capital[f]["book"][asset]-=n
                rows[f]["nominal_depreciation_yen"]=rows[f].get("nominal_depreciation_yen",0)+n
    for t in tx:
        if t["gdp_component"]=="cfc":
            continue
        assets=nonfinancial(t,ledger.opening)
        if t["payer"]!="NFC" or not assets:
            continue
        for (_,asset), amount in assets.items():
            if asset not in ASSETS:
                continue
            buyer=t["buying_industry"]
            weights={f:s["initial"] for f,s in capital.items()}
            assert amount>=0
            pieces={buyer:amount} if buyer in F else spread(amount,weights)
            units={buyer:quantity(t)} if buyer in F else spread(quantity(t),weights)
            for f,n in pieces.items():
                row=rows[f];s=capital[f]
                s["book"][asset]+=n
                if n or units[f]:
                    product=t["io_cell"].split("/")[1]
                    delay=cfg["activation_months"].get(product,cfg["activation_months"]["other"])
                    s["pipeline"].append(dict(ready_month=month+delay,units=units[f],nominal_yen=n))
                    row["acquired_units"]=row.get("acquired_units",0)+units[f]
                    row["acquired_yen"]=row.get("acquired_yen",0)+n
                    if t.get("capital_order"):
                        row["dynamic_delivered_units"]=row.get("dynamic_delivered_units",0)+units[f]
                        row["dynamic_delivered_yen"]=row.get("dynamic_delivered_yen",0)+n
                    deliveries.append(dict(investor=f,owner="NFC",supplier=product,recipient=t["recipient"],
                        tx_id=t["tx_id"],order_id=t["reference_tx_id"],asset=asset,price_index=t.get("price_index",1),
                        import_stage=t["io_cell"].split("/")[-1],units=units[f],gfcf_yen=n,
                        settled_yen=n if t["settlement"]=="cash" else 0,activation_month=month+delay,
                        dynamic_order=bool(t.get("capital_order"))))
    delivered=Counter()
    for r in deliveries:
        if r["dynamic_order"]:
            delivered[r["order_id"]]+=r["units"]
    for group in templates.values():
        for t in group:
            if t.get("capital_order"):
                missing=orders[t["tx_id"]]-delivered[t["tx_id"]]
                assert missing>=0
                if missing:
                    capital[t["buying_industry"]]["orders"][t["tx_id"]]=missing
    for f,s in capital.items():
        r=rows[f]
        dep=forecast[f] if f in forecast else min(s["active"],round(r.get("nominal_depreciation_yen",0)*Fraction(cfg["physical_depreciation_ratio"])))
        s["active"]-=dep
        pending=sum(x["units"] for x in s["pipeline"])
        # Retained legacy acquisitions also contribute to replacement; unpaid requests are no liability.
        s["backlog"]=max(0,s["backlog"]+dep-r.get("acquired_units",0))
        real_result=r["opening_active_units"]+r["opening_pipeline_units"]+r.get("acquired_units",0)-dep
        assert real_result==s["active"]+pending and s["active"]>=0 and min(s["book"].values())>=0
        actual=industry[f]["output"]
        plan=planning[f]
        demand=feedback[f]["sales"]+feedback[f]["funded_supply_gap"]
        s["signals"]=dict(effective_demand_units=demand,wanted_units=plan["wanted_units"],actual_units=actual,
            depreciation_units=dep,
            operating_and_mixed_yen=industry[f]["operating_surplus"]+industry[f]["mixed_income"])
        delivered = r.get("dynamic_delivered_units",0)
        order = r.get("ordered_units",0)
        mix = spread(delivered,dict(replacement=r.get("replacement_plan_units",0), expansion=r.get("expansion_plan_units",0)))
        if r.get('extra18'):
            # With the discretionary buffer in use, fill already approved replacement units first.
            rep=min(delivered,r['replacement_plan_units'])
            mix=dict(replacement=rep,expansion=delivered-rep)
        nominal_mix = spread(r.get("dynamic_delivered_yen",0),mix)
        old_orders = r.get("prior_unfilled_order_units",0)
        reconfirmed = min(old_orders,order)
        if cfg.get("audit_A"):
            s["signals"]["retained_delivered_units"]=r.get("acquired_units",0)-r.get("dynamic_delivered_units",0)
        r.update(delivered_replacement_units=mix["replacement"], delivered_expansion_units=mix["expansion"],
            delivered_replacement_yen=nominal_mix["replacement"], delivered_expansion_yen=nominal_mix["expansion"],
            reconfirmed_order_units=reconfirmed, new_order_units=order-reconfirmed, canceled_prior_units=old_orders-reconfirmed,
            not_delivered_units=order-delivered, fixed_capital_residual_yen=r["closing_book_yen"]-sum(s["book"].values()) if "closing_book_yen" in r else
                sum(s["book"].values())-r["opening_book_yen"]-r.get("acquired_yen",0)+r.get("nominal_depreciation_yen",0))
        assert r["fixed_capital_residual_yen"]==0
        assert delivered<=order and order-delivered==sum(s["orders"].values())
        r.update(physical_depreciation_units=dep,closing_active_units=s["active"],closing_pipeline_units=pending,
            closing_real_units=real_result, closing_book_yen=sum(s["book"].values()),update_shortfall_units=s["backlog"],
            unfilled_order_units=sum(s["orders"].values()), closing_cash_yen=cash[f],
            forecast_units=plan["forecast_units"], wanted_units=plan["wanted_units"], effective_demand_units=demand,
            actual_units=actual, utilization=actual/max(1,r["fixed_capacity_units"]))
    for asset in ASSETS:
        assert sum(s["book"][asset] for s in capital.values())==ledger.b["NFC","nonfinancial_asset:"+asset]
    return deliveries



# rev9: frozen opening cohorts, one auxiliary commit after settlement convergence.
import hashlib, json, math
from pathlib import Path
life = json.loads(Path(__file__).with_name('capital_config.json').read_bytes())['service_years']
prior = None
forecast = {}
def digest(x):
    return hashlib.sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()

def version():
    return digest([life,'Weibull2-v1'])

def divide(n, weights):
    # Largest remainders, stable tie order, integer numerators.
    if not n:return [0]*len(weights)
    den=sum(weights)
    assert den>0
    z=[divmod(n*w,den) for w in weights]
    a=[x for x,r in z]
    for i in sorted(range(len(z)),key=lambda i:-z[i][1])[:n-sum(a)]:a[i]+=1
    return a

def seed_age(s):
    rows=[]
    for k,value in s['book'].items():
        if not value:continue
        ages=range(6,36*life[k],12)
        survival=[math.exp(-math.pi/4*(a/(12*life[k]))**2) for a in ages]
        physical=divide(value,[round(x*10**12) for x in survival])
        books=divide(value,[round(x*x*10**12) for x in survival])
        for a,b,u in zip(ages,books,physical):
            if b or u:rows.append([k,1-a,1-a,b,u,0,0])
    assert sum(x[4] for x in rows)==s['active']
    return rows

def hazard(k,age):
    return round(-math.expm1(-math.pi/4*(2*age+1)/(12*life[k])**2)*10**12)

def bounded(n,stock,weights):
    assert 0<=n<=sum(stock)
    paid=[0]*len(stock)
    while n:
        parts=divide(n,[w if u>p else 0 for w,u,p in zip(weights,stock,paid)])
        for i,x in enumerate(parts):
            v=min(x,stock[i]-paid[i])
            paid[i]+=v
            n-=v
    return paid

def prepare(state,m,stage):
    global opening,risks,forecast
    assert stage in ('V1','V2')
    if m==1:
        opening={f:seed_age(s) for f,s in initial(state).items()}
    else:
        assert prior['month']==m-1
        opening=prior['groups']
    risks={f:[x[4]*hazard(x[0],m-x[2]) if m>=x[2] else 0 for x in rows] for f,rows in opening.items()}
    forecast={}
    if stage=="V2":
        forecast={f:(sum(w)+500_000_000_000)//10**12 for f,w in risks.items()}

def commit(b,m):
    tables=b['tables']
    groups={}
    for r in tables['productive_fixed_capital']:
        f=r['industry']
        s=b['state']['capital_state'][f]
        rows=[x[:5]+[0,0] for x in opening[f] if x[3] or x[4]]
        stock=[x[4] if x[2]<=m else 0 for x in rows]
        assert sum(stock)==r['active_units']
        risk=[w for w,x in zip(risks[f],opening[f]) if x[3] or x[4]]
        wear=bounded(r['physical_depreciation_units'],stock,risk)
        for x,v in zip(rows,wear):x[4]-=v;x[5]=v
        buys=Counter()
        for t in tables['equipment_deliveries']:
            if t['investor']!=f:continue
            key=t['asset'],t['activation_month']
            if not buys[key]:
                rows.append([key[0],m,key[1],0,0,0,0])
                buys[key]=len(rows)
            x=rows[buys[key]-1]
            x[3]+=t['gfcf_yen'];x[4]+=t['units']
        for k,v in s['book'].items():
            pool=[x for x in rows if x[0]==k and x[1]<m]
            dep=sum(x[3] for x in rows if x[0]==k)-v
            assert 0<=dep<=sum(x[3] for x in pool)
            for x,d in zip(pool,divide(dep,[x[3] for x in pool])):x[3]-=d;x[6]=d
        assert sum(x[6] for x in rows)==r.get('nominal_depreciation_yen',0)
        assert sum(x[4] for x in rows if x[2]<=m)==s['active']
        assert sum(x[4] for x in rows if x[2]>m)==r['closing_pipeline_units']
        groups[f]=rows
    return dict(month=m,groups=groups)



# rev18: committed NFC expense observations only, outside the settlement retry loop.
reserve18 = {}
history18 = []
source18 = {}
def expense18(tx,limits=()):
    out={f:Counter() for f in F}
    for t in tx:
        f=t.get('buying_industry')
        if f not in out or t['payer']!='NFC' or t['settlement'] not in ('cash','accrual'):continue
        if t['item'] in ('wage','employer_actual_gov','employer_actual_pension'):kind='labor'
        elif t['io_cell'].startswith(('D/','M/')):
            if t['recipient']=='NFC' and f==t['supply_industry']:continue
            kind='input'
        else:continue
        out[f][kind]+=val(t)
        if t['settlement']=='accrual':out[f]['accrued']+=val(t)
    for x in limits:
        t=source18.get(x.get('reference_tx_id'))
        if t and x['payer']=='NFC' and t['settlement']=='cash' and t['io_cell'].startswith(('D/','M/')):
            f=t['buying_industry']
            if f in out and not (t['recipient']=='NFC' and f==t['supply_industry']):
                out[f]['blocked']+=x['unmet_yen']
    for d in out.values():d['need']=d['input']+d['labor']+d['blocked']
    return out

def target18(base,prior,n,months):
    assert n>0 and Fraction(months)>=0
    used=prior[-n:]
    total=sum(used)+(n-len(used))*base
    return round(Fraction(total,n)*Fraction(months))

def own18(c,h,r,renew,flex):
    strict=max(0,c-max(h,r))
    return max(strict,min(renew,max(0,c-h))) if flex else strict
