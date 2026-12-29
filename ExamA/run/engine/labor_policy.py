"""Deterministic labor roster, contract pricing and household income satellite."""
from engine import *
from fractions import Fraction
from copy import deepcopy

COMP=("wage","employer_actual_gov","employer_actual_pension","employer_imputed")
TAX=("household_income_tax","household_actual_social_contributions_to_G")
BENEFIT=("cash_social_security_benefits","government_social_assistance","private_pension_benefits","other_employer_social_cash_benefits")

@lru_cache(None)
def setup():
    from financial_reconstruction import rebuild
    source,_=rebuild(ref('monthly_transaction_plan'),ref('financial_counterpart_matrix'))
    b={r["sector"]:r for r in read("industry_baseline")}
    wages=Counter()
    for t in source:
        if t["item"]=="wage":wages[t["buying_industry"],t["payer"]]+=val(t)
    legacy=readfile(IN/"person_household.csv")
    pop=read("population_employment")
    targets=[int(r["model_households"]) for r in pop if r["group"]=="household size"]
    sizes={f"H{i:03}":n for i,n in enumerate(n for n,num in enumerate(targets,1) for _ in range(num))}
    placed=defaultdict(list);overflow=[]
    for r in sorted(legacy,key=lambda x:int(x["person"])):
        hh=f"H{int(r['household']):03}"
        i=int(r["person"])
        if len(placed[hh])<sizes[hh]:placed[hh].append(i)
        else:overflow.append(i)
    left=iter(overflow)
    for h,n in sizes.items():
        placed[h].extend(next(left) for _ in range(n-len(placed[h])))
    membership={str(i):h for h,ids in placed.items() for i in ids}
    assert len(membership)==1000 and len(sizes)==450
    # Preserve approved aggregate margins. No linked role/age survey exists for this roster.
    households=sorted(sizes,key=lambda h:(int(h[1:])*173)%449)
    workforce=[str(placed[h][0]) for h in households[:335]]
    used=set(workforce)
    rest=[str((i*373)%1000) for i in range(1000) if str((i*373)%1000) not in used]
    workforce+=rest[:184]
    residents={p:dict(household=h,age_group="15–64",initial_role="nonlabor") for p,h in membership.items()}
    for i,p in enumerate(rest[184:]):
        residents[p]["age_group"]="0–14" if i<125 else "65+" if i<125+263 else "15–64"
    pools={};jobs={}
    cursor=0
    for f in F:
        n=val(b[f],"employees")
        payers={p:a for (i,p),a in sorted(wages.items()) if i==f and a}
        # Retain each observed employer role when the total has room.
        allocation=spread(n-len(payers),payers)
        pools[f]={p:allocation[p]+1 for p in payers}
        if f=="F3" and __import__("os").getenv("MV_F3")=="1":
            market=n-pools[f]["G"]
            pools[f]["HH"]=round(market/13)
            pools[f]["NFC"]=market-pools[f]["HH"]
        for p,count in pools[f].items():
            for i in workforce[cursor:cursor+count]:
                jobs[i]=[f,p]
                residents[i]["initial_role"]="employee"
            cursor+=count
    import financial_reconstruction as fr
    if fr.managed:
        # Keep all jobs outside the two market financial employers identical.
        original,_=rebuild(ref('monthly_transaction_plan'),ref('financial_counterpart_matrix'),original=True)
        base=Counter()
        for t in original:
            if t['item']=='wage' and t['buying_industry']=='F6':base[t['payer']]+=val(t)
        base=dict(sorted((k,v) for k,v in base.items() if v))
        counts=spread(sum(pools['F6'].values())-len(base),base)
        ids=[i for i,job in jobs.items() if job[0]=='F6']
        roles=[p for p in base for _ in range(counts[p]+1)]
        fin=('BANK','OFI')
        slots=sum(p in fin for p in roles)
        split=spread(slots-2,{p:wages['F6',p] for p in fin})
        replacements=iter([p for p in fin for _ in range(split[p]+1)])
        roles=[next(replacements) if p in fin else p for p in roles]
        pools['F6']=dict(sorted(Counter(roles).items()))
        for i,p in zip(ids,roles):jobs[i]=['F6',p]
    assert cursor==444
    other={}
    for f in F:
        n=val(b[f],"self_employed")+(1 if f in ("F4","F6") else 0)
        other[f]=n
        for i in workforce[cursor:cursor+n]:
            residents[i]["initial_role"]="other_employed"
            residents[i]["industry"]=f
        cursor+=n
    assert cursor==501
    for p in workforce[cursor:]:residents[p]["initial_role"]="unemployed"
    assert len(workforce[cursor:])==18
    reference_contract={h:0 for h in sizes}
    for f in F:
        for p,n in pools[f].items():
            weights={i:1 for i,job in jobs.items() if job==[f,p]}
            for i,v in spread(wages[f,p],weights).items():
                reference_contract[membership[i]]+=v
    return dict(pop=residents,sizes=sizes,pools=pools,initial_jobs=jobs,other=other,
        wages=dict(wages),reference_contract=reference_contract,
        reference_pay=sum(wages.values()),basis={f:val(b[f],"month_output_yen") for f in F})

def pay_weights(jobs,f,k):
    s=setup()
    return {i:(s.get('contract',{}).get(i,round(Fraction(s['wages'][f,k],s['pools'][f][k]))) if k=='NFC' else 1)
            for i,j in jobs.items() if j==[f,k]}

def state_initial():
    s=setup()
    return dict(jobs=deepcopy(s["initial_jobs"]),unemployment={p:0 for p,r in s["pop"].items() if r["initial_role"]=="unemployed"},
                remainder=dict.fromkeys(F,"0"),low=dict.fromkeys(F,0),index=dict.fromkeys(F,"1"),signals={},income={})

def clip(n,a,b):
    return min(b,max(a,n))

def wage_index(old,gap,margin,cpi,cfg):
    target=clip(1+Fraction(cfg["wage_sensitivity"])*(gap+margin)+Fraction(cfg["wage_cpi_weight"])*(cpi-1),
                Fraction(1,10),Fraction(3))
    change=(target/old-1)*Fraction(cfg["wage_up_speed"] if target>old else cfg["wage_down_speed"])
    limit=Fraction(cfg["wage_month_limit"])
    actual=clip(change,-limit,limit)
    return Fraction(round(old*(1+actual)*1000000),1000000),float(target),actual!=change

def ranked(ids,month):
    return sorted(ids,key=lambda p:((int(p)*373+month*83)%1009,int(p)))

def prepare(prior,plans,cash,month,cfg,plant=None):
    s=setup(); result=deepcopy(prior or state_initial()); jobs=result["jobs"];unemp=result["unemployment"]
    for p in unemp:unemp[p]+=1
    settings=cfg or {}
    enabled=bool(prior and settings.get("employment"))
    wage=bool(prior and settings.get("wage"))
    requests={};diagnostics=[]; events=[]
    for f in F:
        initial=s["pools"][f]["NFC"]; cap=s["basis"][f]
        n=sum(job==[f,"NFC"] for job in jobs.values())
        sig=result["signals"].get(f,{})
        requested=plans[f]["plan_units"] if plans else cap
        prev=sig.get("requested",cap)
        prev_actual=sig.get("actual",cap)
        # Keep the planned component so previous labor shortages do not erase vacancies.
        weight=Fraction(settings.get("labor_plan_weight","1/2"))
        rate=clip(Fraction(prev,cap)*weight+Fraction(prev_actual,cap)*(1-weight),0,Fraction(plant[f],cap) if plant else 1)
        target=Fraction(initial)*rate
        gap=target-n
        band=Fraction(initial)*Fraction(settings.get("retention_band","1/50"))
        low=result["low"][f]+1 if gap < -band else 0
        result["low"][f]=low
        carry=Fraction(result["remainder"][f])
        signed=0
        unit_wage=Fraction(s["wages"][f,"NFC"],initial)
        old=Fraction(result["index"][f])
        index,goal,limit=wage_index(old,gap/max(initial,1),Fraction(sig.get("margin_delta","0")),
                 Fraction(sig.get("cpi","1")),settings) if wage else (Fraction(1),1.0,False)
        result["index"][f]=str(index)
        if enabled and (gap>0 or low>=int(settings["low_months"])):
            speed=Fraction(settings["hire_speed"] if gap>0 else settings["separation_speed"])
            effort=gap*speed+(carry if carry*gap>0 else 0)
            signed=int(effort)
            result["remainder"][f]=str(effort-signed)
        else:result["remainder"][f]="0"
        if signed<0:
            for p in ranked([p for p,job in jobs.items() if job==[f,"NFC"]],month)[:min(-signed,n)]:
                del jobs[p];unemp[p]=0
                events.append(dict(person=p,household=s["pop"][p]["household"],industry=f,employer="NFC",event="separation",prior_unemployment=0))
        budget=max(0,int(Fraction(cash.get(f,0),1)/(unit_wage*index))-n)
        requests[f]=min(max(0,signed),budget)
        diagnostics.append(dict(industry=f,opening_market_workers=n,desired_market_workers=float(target),
             requested_hires=max(0,signed),requested_separations=max(0,-signed),hire_budget_workers=budget,
             consecutive_low=low,wage_index=float(index),wage_target=goal,wage_limit_hit=limit,
             unrestricted_plan_units=requested))
    # Proportional apportionment of vacancies, rotating ties by the month.
    ordered=F[month%len(F):]+F[:month%len(F)]
    quotas=spread(min(sum(requests.values()),len(unemp)),{f:requests[f] for f in ordered})
    available=iter(sorted(unemp,key=lambda p:(-unemp[p],(int(p)*373+month*83)%1009)))
    for f,n in quotas.items():
        for _ in range(n):
            p=next(available); duration=unemp.pop(p);jobs[p]=[f,"NFC"]
            events.append(dict(person=p,household=s["pop"][p]["household"],industry=f,employer="NFC",event="hire",prior_unemployment=duration))
    counts=Counter(tuple(job) for job in jobs.values())
    for row in diagnostics:
        f=row["industry"];base=s["basis"][f];n=sum(counts[f,p] for p in s["pools"][f])
        capacity=base*(n+s["other"][f])//(sum(s["pools"][f].values())+s["other"][f])
        row.update(closing_market_workers=counts[f,"NFC"],actual_hires=quotas[f],
          actual_separations=sum(e["industry"]==f and e["event"]=="separation" for e in events),
          closing_workers=n,other_workers=s["other"][f],labor_capacity_units=capacity,
          combined_capacity_units=min(plant[f] if plant else base,capacity))
    assert len(jobs)+len(unemp)==474 and not set(jobs)&set(unemp)
    return result,diagnostics,events,counts

def contract_amount(t,counts,indices):
    f=t["buying_industry"];p=t["payer"]
    if p!="NFC" or t["item"] not in COMP:return val(t)
    n=setup()["pools"][f]["NFC"]
    return round(Fraction(val(t)*counts[f,p],n)*Fraction(indices[f]))

fixed_di=None
def income_multiplier(prior_income,cfg,household_sizes):
    base=dict.fromkeys(household_sizes,Fraction(1))
    if not cfg or not cfg.get("income") or not prior_income:return base
    for h,n in household_sizes.items():
        ref=fixed_di[h] if fixed_di is not None else prior_income[h]["reference"]
        actual=prior_income[h]["comparable_income"]
        denominator=max(100000*n,abs(ref))
        base[h]=max(Fraction(0),1+Fraction(cfg["income_response"])*Fraction(actual-ref,denominator))
    return base
def wage_events(tx,state,pop):
    # Reconstruct from immutable opening claims on every preview / retry.
    old=deepcopy(state.get('payroll_arrears',{}))
    new={};events={}
    for t in tx:
        if t['item']!='wage' or t['payer']=='HH' or t['recipient']!='HH':continue
        mode=t['settlement']
        if mode not in ('accrual','arrears_payment'):continue
        ref=t['reference_tx_id'];key=t['tx_id'];n=val(t)
        assert key not in events and n>=0
        if mode=='accrual':
            w=pay_weights(state['jobs'],t['buying_industry'],t['payer'])
            assert w
            bill=Counter()
            for p,v in spread(n,w).items():bill[pop[p]['household']]+=v
            new.setdefault(ref,Counter()).update(bill)
            events[key]=(dict(bill),{})
        else:
            assert t['arrears_instrument']=='payable:'+ref
            parts=[]
            for source in (old,new):
                debt=source.get(ref,{})
                paid=spread(min(n,sum(debt.values())),debt)
                for hh,v in paid.items():
                    debt[hh]-=v
                    assert debt[hh]>=0
                n-=sum(paid.values());parts.append(paid)
            assert n==0,(ref,n)
            events[key]=tuple(parts)
    for ref,bill in new.items():
        d=old.setdefault(ref,{})
        for hh,v in bill.items():d[hh]=d.get(hh,0)+v
    return events,{k:{h:n for h,n in d.items() if n} for k,d in old.items() if any(d.values())}

def collect(tx, labor_state, rows, counts, nominal, industry, cfg):
    s=setup();jobs=labor_state["jobs"];sizes=s["sizes"]
    people=s["pop"]; indices=labor_state["index"]
    people_rows={p:dict(person=p,household=r["household"],industry=jobs.get(p,[r.get("industry",""),""])[0],
              employer=jobs.get(p,["",""])[1],employment_state="employee" if p in jobs else
              "unemployed" if p in labor_state["unemployment"] else r["initial_role"],
              unemployment_months=labor_state["unemployment"].get(p,0),contract_yen=0,paid_yen=0)
              for p,r in people.items()}
    h={i:Counter() for i in sizes}; bills=defaultdict(Counter)
    import aid5
    paid,past=aid5.parts(tx)
    for hh in h:
        idx=int(hh[1:])
        h[hh]['benefits']+=int(aid5.due[idx])
        h[hh]['nonwage_cash']+=int(paid[idx]+past[idx])
    events,pending=wage_events(tx,labor_state,people)
    workers=defaultdict(dict)
    for f,k in set(map(tuple,jobs.values())):workers[f,k]=pay_weights(jobs,f,k)
    for t in tx:
        if t.get("reference_tx_id")=="R01017":continue
        mode=t["settlement"]; name=t["item"]; n=val(t)
        a,b=t["payer"],t["recipient"];k=t["buying_industry"]
        if name=="wage" and mode=="arrears_payment" and a!="HH" and b=="HH":
            for part in events[t["tx_id"]]:
                for hh,v in part.items():h[hh]["past_wage_cash"]+=v
            continue
        if name=="wage" and k:
            eligible=workers[k,a]
            assert eligible or not n
            if not eligible:continue
            for p,v in spread(n,eligible).items():
                hh=people[p]["household"]
                h[hh]["gross_wage"]+=v
                people_rows[p]["contract_yen"]+=v
                bills[k,a]["contract"]+=v
                if mode=="cash":
                    h[hh]["wage_cash"]+=v
                    people_rows[p]["paid_yen"]+=v
                    bills[k,a]["paid"]+=v
                elif mode=="accrual":
                    bills[k,a]["unpaid"]+=v
                else:bills[k,a]["memo"]+=v
            continue
        if name in COMP and k:
            bills[k,a]["employer_contribution"]+=n
            continue
        if a=='HH' and mode=='credit_interest_recovery':
            for hh,v in spread(n,sizes).items():h[hh]['nonwage_cash']-=v
        if a=='HH' and mode in ('credit_interest_cash','credit_interest_accrued'):
            mode='cash' if mode=='credit_interest_cash' else 'accrual'
        if recovery(t,h,sizes):continue
        if a==b or "HH" not in (a,b) or mode not in ("cash","accrual"):
            continue
        if t["category"]!="current":continue
        if t["io_cell"]:
            if (b=="HH" or t["io_cell"].startswith(("D/","M/"))) and mode=="cash":
                signed=n if b=="HH" else -n
                weights={i:0 for i in sizes}
                for p,r in people.items():
                    if r["initial_role"]=="other_employed" and r["industry"] in (k,t["supply_industry"]):weights[r["household"]]+=1
                for hh,v in spread(abs(signed),weights if sum(weights.values()) else sizes).items():
                    h[hh]["cash_business_proxy"]+=v if signed>=0 else -v
            continue
        sign=1 if b=="HH" else -1
        key=("income_tax" if name==TAX[0] else "employee_social" if name==TAX[1] else
              "property_income" if ("interest" in name or "dividend" in name) else
              "benefits" if name in BENEFIT else "other_current_transfer")
        weights={hh:x["gross_wage"] for hh,x in h.items()} if name in TAX else sizes
        for hh,v in spread(n,weights if any(weights.values()) else sizes).items():
            h[hh][key]+=sign*v
            if mode=="cash":h[hh]["nonwage_cash"]+=sign*v
    # Gross employer social contributions imputed to workers are debited back
    # as employer social contributions and thus have zero net effect on DI.
    for (f,p),bill in bills.items():
        for member,v in spread(bill["employer_contribution"],workers[f,p]).items():
            h[people[member]["household"]]["employer_contribution"]+=v
    nominal_by={r["industry"]:r for r in nominal.get("costs",[])}
    for f,v in industry.items():
        mixed=v["mixed_income"]
        if f in nominal_by:
            total=nominal_by[f]["net_operating_and_mixed_yen"]
            item=next(z for z in read("industry_baseline") if z["sector"]==f)
            mixed=round(Fraction(total*s["other"][f],sum(s["pools"][f].values())+s["other"][f]))
        weights={hh:0 for hh in sizes}
        for p,r in people.items():
            if r.get("industry")==f and r["initial_role"]=="other_employed":weights[r["household"]]+=1
        for hh,a in spread(abs(mixed),weights if any(weights.values()) else sizes).items():
            h[hh]["mixed_statistical"]+=a if mixed>=0 else -a
    cpi=nominal.get("cpi",1)
    past=labor_state["income"]
    taxes=sum(-val(t) for t in tx if t["item"] in TAX)
    reference_tax=-sum(val(t) for t in ref("monthly_transaction_plan") if t["item"] in TAX)
    reference_alloc=spread(-reference_tax,s["reference_contract"])
    continuation={}
    family=[]
    for hh,c in h.items():
        transfers=sum(c[k] for k in ("property_income","benefits","other_current_transfer"))
        di=c["gross_wage"]+c["mixed_statistical"]+transfers+c["income_tax"]+c["employee_social"]
        cash_di=c["wage_cash"]+c["past_wage_cash"]+c["cash_business_proxy"]+c["nonwage_cash"]
        household_ref=s["reference_contract"][hh]-reference_alloc[hh]+transfers+c["mixed_statistical"]
        if fixed_di is not None:household_ref=fixed_di[hh]
        family.append(dict(household=hh,members=sizes[hh],**dict(c),nominal_di_yen=di,real_di_yen=round(di/cpi),
             cash_di_yen=cash_di,nominal_di_per_person_yen=round(di/sizes[hh]),counterfactual_di_yen=household_ref,
             change_from_previous_yen=di-past[hh]["comparable_income"] if hh in past else 0))
        continuation[hh]=dict(comparable_income=di,reference=household_ref)
    assert sum(r["cash_di_yen"] for r in family)==sum(c["wage_cash"]+c["past_wage_cash"]+c["cash_business_proxy"]+c["nonwage_cash"] for c in h.values())
    assert all(v["contract"]==v["paid"]+v["unpaid"]+v["memo"] for v in bills.values())
    labor_state["income"]=continuation
    labor_state["payroll_arrears"]={k:{h:n for h,n in v.items() if n} for k,v in pending.items() if any(v.values())}
    avg=Counter()
    for r in rows:
        f=r["industry"];cost=nominal_by.get(f,{})
        sales=cost.get("nominal_sales_yen",0)
        margin=Fraction(cost.get("net_operating_and_mixed_yen",0),max(sales,s["basis"][f]//4,1))
        prior=labor_state["signals"].get(f,{})
        reference_margin=Fraction(prior.get("reference_margin",str(margin)))
        labor_state["signals"][f]=dict(requested=r["unrestricted_plan_units"],actual=industry[f]["output"],
              cpi=str(cpi),reference_margin=str(reference_margin),margin_delta=str(clip(margin-reference_margin,-1,1)))
        gross=sum(x["contract"] for (i,p),x in bills.items() if i==f)
        paid=sum(x["paid"] for (i,p),x in bills.items() if i==f)
        n=r["closing_workers"];contract=gross/max(n,1)
        r.update(nominal_wage_yen=contract,real_wage_yen=contract/cpi,
                 real_wage_index=r["wage_index"]/cpi,wage_contract_yen=gross,wage_paid_yen=paid,
                 wage_unpaid_yen=sum(x["unpaid"] for (i,p),x in bills.items() if i==f),
                 contribution_yen=sum(x["employer_contribution"] for (i,p),x in bills.items() if i==f),
                 labor_use=industry[f]["output"]/max(r["labor_capacity_units"],1),
                 labor_productivity_units=industry[f]["output"]/max(n+r["other_workers"],1),
                 labor_headroom_workers=max(0,n+r["other_workers"]-(n+r["other_workers"])*industry[f]["output"]/max(r["labor_capacity_units"],1)),
                 actual_output_units=industry[f]["output"],labor_lost_plan_units=max(0,r["unrestricted_plan_units"]-r["combined_capacity_units"]),
                 production_cost_yen=cost.get("production_cost_yen"),nominal_sales_yen=sales,
                 operating_and_mixed_yen=cost.get("net_operating_and_mixed_yen"))
    stats=dict(population=1000,households=450,labor_force=519,employees=len(jobs),
               employed=len(jobs)+45,other_employed=45,unemployed=len(labor_state["unemployment"]),
               unemployment_rate=len(labor_state["unemployment"])/519,
               employment_rate=(len(jobs)+45)/875,
               average_unemployment_months=sum(labor_state["unemployment"].values())/max(len(labor_state["unemployment"]),1),
               nominal_di_yen=sum(r["nominal_di_yen"] for r in family),
               real_di_yen=round(sum(r["nominal_di_yen"] for r in family)/cpi),
               cash_di_yen=sum(r["cash_di_yen"] for r in family),cpi=cpi,
               payroll_contract_yen=sum(x["contract"] for x in bills.values()),payroll_paid_yen=sum(x["paid"] for x in bills.values()),
               employee_tax_contributions_yen=-taxes,
               employer_contributions_yen=sum(x["employer_contribution"] for x in bills.values()))
    reconciliation=[dict(industry=f,employer=p,**dict(x)) for (f,p),x in sorted(bills.items())]
    return stats,family,list(people_rows.values()),reconciliation


def recovery(t,h,sizes):
    if t['settlement']=='arrears_payment' and t['payer']=='G' and t['recipient']=='HH' and t.get('arrears_instrument') in ('payable:R01016','payable:R01017'):
        for hh,v in spread(val(t),sizes).items():h[hh]['nonwage_cash']+=v
        return True
    return False

def check_recovered(prior,n):
    if not 0<=n<=prior:raise ValueError("benefit recovery exceeds opening claim")
