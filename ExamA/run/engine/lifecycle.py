"""Existing claims, no new loan issue. Values in integer yen."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import json
from engine import spread, val, F
import credit_policy as cp

rules=json.loads(Path(__file__).with_name("life.json").read_bytes())
mode="B0"
length="BASE"

def eligible(t):
    return (mode!="B0" and t.get("financial_product")=="loans"
            and t["payer"] in ("NFC","HH") and t["recipient"] in rules["targets"][mode])

def receivable(g):
    return "life_due_"+g["lender"]+"_"+g["borrower"]

def start(stocks,source):
    groups=[]
    _,weights,_,_=cp.reference()
    for t in source:
        if not eligible(t):continue
        h,i=t["recipient"],t["payer"]
        n=stocks["loans",h,i]
        terms=[int(a*Q(rules["scale"][length])) for a in rules["months"][i]]
        for f,x in spread(n,weights if i=="NFC" else {"HH":1}).items():
            for term,y in spread(x,{a:a for a in terms}).items():
                groups.append(dict(contract=f"{h}-{f}-{term}",instrument="loans",lender=h,borrower=i,industry=f,
                    initial=y,principal_yen=y,origin_term=term,maturity=term,remaining=term,cumulative=0,
                    overdue=0,unpaid=0,missed_months=0,template=t["tx_id"],base_interest=val(t),
                    base_stock=n,extension=0,anchor=0,anchor_paid=0,method="equal principal",evidence="C"))
    assert len(set(g["contract"] for g in groups))==len(groups)==(7*len(rules["months"]["NFC"])+len(rules["months"]["HH"]))*len(rules["targets"][mode])
    reconcile(groups,stocks)
    return groups

def reconcile(groups,stocks):
    for h,i in {(g["lender"],g["borrower"]) for g in groups}:
        s=[g for g in groups if (g["lender"],g["borrower"])==(h,i)]
        assert sum(g["principal_yen"] for g in s)==stocks["loans",h,i]
        assert sum(g["unpaid"] for g in s)==stocks.get((receivable(s[0]),h,i),0)
    for g in groups:
        assert g["initial"]==g["principal_yen"]+g["cumulative"]
        assert 0<=g["overdue"]<=g["principal_yen"] and g["unpaid"]>=0

def due(g,m):
    n=g["initial"]-g["anchor_paid"]
    return g["principal_yen"]-n+n*min(m-g["anchor"],g["maturity"]-g["anchor"])//(g["maturity"]-g["anchor"])

def price(rows):
    a=rows[0]
    w={g["contract"]:g["principal_yen"] for g in rows}
    from financial_reconstruction import annual
    if annual() is not None and a['lender']=='BANK':
        return spread(round(sum(w.values())*annual()/12),w)
    return spread(round(Q(sum(w.values())*a["base_interest"],a["base_stock"])),w)

def plan(state,stocks,source,m,wallet,cfg,equity,reserves,work):
    prior=state.get("life")
    if prior:
        assert (prior["mode"],prior["length"],prior["month"])==(mode,length,m-1)
        groups=deepcopy(prior["groups"])
    else:
        assert m==1
        groups=start(stocks,source)
    reconcile(groups,stocks)
    cpstate=state.get("credit_state",{})
    base,weights,earn,_=cp.reference()
    other=sum(n for (k,h,i),n in stocks.items() if k=="loans" and i=="NFC")-sum(g["principal_yen"] for g in groups if g["borrower"]=="NFC")
    stock=Counter(spread(other,weights))
    fees=Counter()
    for t in source:
        if eligible(t):
            rows=[g for g in groups if g["template"]==t["tx_id"]]
            schedule=price(rows)
            for g in rows:
                f=g["industry"]
                n=schedule[g["contract"]]
                g.update(opening=g["principal_yen"],prior_due=g["overdue"],prior_interest=g["unpaid"],
                         interest=n,requested=due(g,m),scheduled=due(g,m),review="not due")
                assert g["prior_due"]<=g["scheduled"]<=g["opening"]
                if f!="HH":
                    stock[f]+=g["opening"]
                    fees[f]+=n+g["unpaid"]
        elif t.get("parent_tx_id")=="R01025":
            fees.update(spread(val(t),wallet.weights))
    if mode=="B2":
        # One review before screening. Only a contractual deferral, never free cash.
        for g in groups:
            f=g["industry"]
            if f=="HH" or g["extension"] or m!=g["maturity"] or not g["opening"]:continue
            loans=[x for x in cpstate.get("loans",[]) if x["industry"]==f]
            hist=cpstate.get("history",{}).get(f,[]) or [earn[f]]
            charge=fees[f]+sum(sum(cp.dues(x,m))+x["unpaid_interest_yen"] for x in loans)
            peers=[x for x in groups if x["industry"]==f]
            charge+=sum(x["scheduled"] for x in peers)
            term=rules["extend"]
            g.update(review="denied",review_need=work[f]+charge-wallet.balance[f],
                     review_room=int(Q(sum(hist),len(hist))*Q(cfg["max_debt_service_share"]))-int(stock[f]*base)-charge+g["requested"]-((g["opening"]+term-1)//term))
            if (g["review_need"]>0 and g["review_room"]>=0 and equity>0 and reserves>0
                    and not any(x["missed_months"] for x in peers+loans)):
                g.update(extension=m,anchor=m,anchor_paid=g["cumulative"],maturity=m+term,scheduled=0,review="extended")
    principal=Counter()
    for g in groups:principal[g["industry"]]+=g["scheduled"]
    return dict(mode=mode,length=length,month=m,groups=groups,stock=dict(stock),fees=dict(fees),principal=dict(principal))

def pay_interest(book,t,emit):
    for g in book["groups"]:
        if g["template"]!=t["tx_id"]:continue
        x=dict(t,buying_industry=g["industry"] if g["borrower"]=="NFC" else "",contract=g["contract"])
        k=receivable(g)
        old=emit(dict(x,item="legacy_interest_recovery",category="financial",settlement="arrears_payment",
                      arrears_instrument=k),g["prior_interest"],62)
        x.update(life_interest=True)
        paid=emit(x,g["interest"],62)
        gap=g["interest"]-paid
        if gap:emit(dict(x,settlement="accrual",arrears_instrument=k),gap,62)
        g.update(recovered=old,paid_interest=paid,new_unpaid=gap,unpaid=g["prior_interest"]-old+gap)

def update(g,n,m):
    assert 0<=n<=g["scheduled"]<=g["opening"]
    late=g["scheduled"]-n
    g.update(principal_paid=n,principal_yen=g["opening"]-n,cumulative=g["cumulative"]+n,overdue=late,
             remaining=max(0,g["maturity"]-m),mature=m>=g["maturity"],
             missed_months=g["missed_months"]+1 if late or g["unpaid"] else 0)

def settle(book,source,emit,wallet,cash,tx):
    wages=sum(val(t) for t in tx if t["recipient"]=="HH" and t["item"]=="wage" and t["settlement"]=="cash")
    for f in (*F,"HH"):
        rows=[g for g in book["groups"] if g["industry"]==f]
        w={g["contract"]:g["scheduled"] for g in rows}
        available=min(cash["HH"],int(wages*Q(rules["HH_wage_share"]))) if f=="HH" else wallet.usable(f)
        share=spread(min(sum(w.values()),max(0,available)),w)
        for g in rows:
            t=next(t for t in source if t["tx_id"]==g["template"])
            p=dict(t,item="legacy_principal",category="financial",settlement="arrears_payment",
                   arrears_instrument="loans",contract=g["contract"],buying_industry=f if f!="HH" else "")
            p.pop("financial_product",None)
            n=emit(p,share[g["contract"]],66)
            assert n==share[g["contract"]]
            g.update(shared_available=available)
            update(g,n,book["month"])
