"""Domestic NFC credit: demand, shared limits, and loan schedules in integer yen."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from functools import lru_cache

from engine import F, ref, read, val, spread
from price_policy import invoice

PRINCIPAL="loans_6d5"
INTEREST="interest_receivable_6d5"
DEPOSIT="bank_transaction_deposit"

@lru_cache(None)
def reference():
    from financial_reconstruction import rebuild
    tx,_=rebuild(ref('monthly_transaction_plan'),ref('financial_counterpart_matrix'))
    old=sum(val(t,"opening_yen") for t in ref("financial_counterpart_matrix")
            if (t["instrument_id"],t["holder"],t["issuer"])==("loans","BANK","NFC"))
    interest=sum(val(t) for t in tx if t["item"]=="nonfinancial_loan_interest" or t.get("parent_tx_id")=="R01025")
    weights={r["industry"]:val(r,"loans_yen") for r in ref("industry_initial_stocks")}
    earnings=Counter()
    for row in read("value_added"):
        if row["component"] in ("io_operating_surplus","ordinary_cfc","social_cfc"):
            earnings[row["sector"]]+=val(row,"month_yen")
    from financial_reconstruction import annual
    base=Fraction(interest,max(1,old)) if annual() is None else annual()/12
    return base,weights,earnings,interest

def dues(loan,month):
    if month<=loan["issued_month"]:return 0,0
    term=loan["term_months"]
    elapsed=min(term,month-loan["issued_month"])
    cumulative=loan["issued_yen"]*elapsed//term
    due=max(0,cumulative-(loan["issued_yen"]-loan["principal_yen"]))
    interest=invoice(loan["principal_yen"],Fraction(loan["monthly_rate"]))
    return due,interest

def paired_internal(stocks, balance):
    total=0
    for (k,h,i),amount in stocks.items():
        if h!=i or h!='BANK' or not k.startswith('loans'):continue
        for side in ('financial_asset','liability'):
            values=[val(r) for r in balance if r['sector']==h and r['side']==side and r['item']==k+' / BANK']
            if amount<0 or sum(values)!=amount:
                raise ValueError(('unpaired bank loan',k,side,amount,values))
        total+=amount
    return total

def bank_limits(stocks,equity,reserves,loans,cfg):
    deposits=sum(n for (k,h,i),n in stocks.items() if i=="BANK" and k in (DEPOSIT,"bank_time_deposit"))
    loan_assets=sum(n for (k,h,i),n in stocks.items() if h=="BANK" and k.startswith("loans"))
    risk=sum(x["principal_yen"] for x in loans if x["missed_months"]>=cfg["distressed_months"])
    buffer=int(Fraction(risk)*Fraction(cfg["delinquent_risk_weight"]))
    k,l,d=(Fraction(cfg[x]) for x in ("bank_min_equity_to_loans","bank_min_reserves_to_deposits","external_drain_share"))
    basis=loan_assets-cfg.get('paired_internal22',0)
    if basis<0:raise ValueError('negative lending base')
    capital=max(0,int(Fraction(equity,k))-basis-buffer)
    liquid=max(0,int((reserves-l*deposits)/(l+d)))
    limits=dict(bank_equity_yen=equity,opening_bank_loans_yen=loan_assets,opening_deposits_yen=deposits,
                reserves_yen=reserves,at_risk_principal_yen=risk,capital_limit_yen=capital,
                liquidity_limit_yen=liquid,credit_capacity_yen=min(capital,liquid),
                equity_to_loans=float(Fraction(equity,max(1,basis))),
                reserves_to_deposits=float(Fraction(reserves,max(1,deposits))))

    if 'paired_internal22' in cfg:
        limits.update(lending_base22=basis,internal22=loan_assets-basis)
    return limits

def contract_terms(cfg,kind):
    months=cfg[kind+"_months"]
    annual=Fraction(str(cfg[kind+"_annual_rate"]))
    if type(months) is not int or months<=0 or annual<0:
        raise ValueError("invalid loan terms: "+kind)
    return months,annual/12

rules = {}

def average(hist, count, benchmark):
    assert count in (3,6,12)
    recent=hist[-count:]
    return sum(recent)//len(recent) if recent else benchmark

def stock20(opening,review,reserve,strict,own,assets,principal,other,config):
    protected=reserve+min(strict,own)
    liquid=max(0,min(opening,review)-protected)
    h,c=Fraction(config['h']),Fraction(config['cash'])
    assert 0<=h<=1 and 0<=c<=1 and Fraction(config['other'])==0
    marked=int(assets*h)+int(liquid*c)
    return dict(T=min(opening,review),B=protected,K=assets,liquid20=liquid,marked=marked,
                principal20=principal,obligations20=other,D=principal+other,
                S=max(0,marked-principal-other))

def assets20(state,f,m):
    import capital_policy as cp
    active=sum(x[3] for x in cp.opening[f] if x[0] in ('buildings_structures','equipment')
               and x[2]<=m and x[4]>0)
    overdue=sum(x['carry_yen'] for x in state['arrears'] if x['debtor']=='NFC' and
        cp.source18.get(x['instrument'].removeprefix('payable:'),{}).get('buying_industry')==f)
    if f=='F2':
        overdue+=sum(int(t['opening_yen']) for t in state['financial'] if t['instrument_id'] in ('construction_advance','construction_refund') and t['issuer']=='NFC')
    return active,overdue

def limits20(room,stock,ask,rest,long_cost,cost,normal,stop):
    if stop:return 0,0,0
    a=min(ask,room//long_cost)
    b=min(rest,(room-a*long_cost)//cost) if normal else 0
    upper=max(a+b,min(stock,ask+(rest if normal else 0)))
    return min(ask,upper),max(0,upper-ask),a+b

def prepare_credit(state,stocks,wallet,work,capital,month,cfg,equity,reserves,operating_plan=None,book=None):
    from working_capital import cash_path
    credit=deepcopy(state.get("credit_state",dict(loans=[],next_id=1,history={})))
    base_rate,weights,benchmark,legacy_interest=reference()
    refi_term,refi_rate=contract_terms(cfg,"refinancing")
    inherited=sum(n for (k,h,i),n in stocks.items() if k=="loans" and i=="NFC")
    inherited_by=spread(inherited,weights)
    legacy_month=spread(legacy_interest,weights)
    groups=book["groups"] if book else []
    if book:
        inherited_by=book["stock"]
        assert sum(inherited_by.values())==inherited
        legacy_month=book["fees"]
    import renew
    if getattr(renew,'consolidate22',False):
        balance=state['balance_sheet'] if state else ref('opening_balance_sheet')
        cfg=dict(cfg,paired_internal22=paired_internal(stocks,balance))
    supply=bank_limits(stocks,equity,reserves,credit["loans"]+credit.get("homes",[])+[x for x in groups if x["lender"]=="BANK"],cfg)
    staged=renew.policy in (1,3,4)
    if staged:
        existing_at_open=credit["loans"]+credit.get("homes",[])+[x for x in groups if x["lender"]=="BANK"]
        renew.stage(supply)
    if renew.window:
        renew.refresh(credit,groups,month,70 if renew.policy==4 else 80)
    decisions=[];eligible={}
    for f in F:
        existing=[x for x in credit["loans"] if x["industry"]==f]
        scheduled=sum(sum(dues(x,month))+x["unpaid_interest_yen"] for x in existing)
        legacy=legacy_month[f]
        cash=wallet[f]
        cap=capital.get(f,{})
        claim=scheduled+legacy+(book["principal"][f] if book else 0)
        stress=int(inherited_by[f]*base_rate)
        risk_buffer=renew.buffer(renew.policy,stress,groups,f)
        audit=None
        timing=[]
        op=work[f]
        if operating_plan is not None:
            expenses,receipts=operating_plan[f]
            op,timing=cash_path(cash,expenses,receipts,claim)
            if 111 in expenses and book:
                next_cost=expenses[111]
                at_close=cash+sum(receipts.values())-sum(expenses.values())+next_cost-claim
                gap=max(0,next_cost-max(0,at_close))
                if renew.mode>=2:
                    hist=credit["history"].get(f,[])[-3:] or [benchmark[f]]
                    margin=int((sum(hist)//len(hist))*Fraction(cfg["max_debt_service_share"]))-claim-risk_buffer
                    clean=not any(x["missed_months"] for x in groups+existing if x["industry"]==f)
                    audit=renew.review(book,f,month,gap,margin,clean,supply)
                    if audit["relief"]:
                        claim-=audit["relief"]
                        op,timing=cash_path(cash,expenses,receipts,claim)
                        at_close+=audit["relief"]
                        gap=max(0,next_cost-max(0,at_close))
                    audit.update(forecast_after=gap,next_cost=next_cost,projected_close=at_close)
                timing[-1].update(projected_after_debt=at_close,continuity_gap=gap)
                op=max(op,max(0,cash-claim)+gap) if gap else op
        import home_g as hg
        if hg.projects and f=='F2':
            hg.review(credit,groups,month,supply)
            op=__import__('renew23').forecast(op,credit)
        cap_cost=cap.get("requested_budget_yen",0)
        reserve=max(op,cap.get("operating_reserve_yen",0),cap.get("confirmed_payments_proxy_yen",0))
        available=max(0,cash-claim)
        internal_work=min(op,available)
        capital_self=max(0,available-reserve)
        if 'flex18' in cap:
            from capital_policy import own18
            protected=max(op,cap['confirmed_payments_proxy_yen'])
            strict=capital_self
            capital_self=own18(available,protected,cap['operating_reserve_yen'],cap['renew18'],cap['flex18'])
            cap.update(h18=protected,strict18=strict,extra18=capital_self-strict)
        need={"working":max(0,op-internal_work),"investment":max(0,cap_cost-capital_self)}
        history=credit["history"].get(f,[]) or [benchmark[f]]
        ocf=average(history,rules["window"],benchmark[f]) if rules else sum(history)//len(history)
        distress=any(x["missed_months"]>=cfg["distressed_months"] for x in existing)
        if book:
            distress=distress or any(x["industry"]==f and x["missed_months"]>=cfg["distressed_months"] for x in groups)
        current_debt=sum(x["principal_yen"] for x in existing)
        # Baseline liabilities are serviced as in the original model. Charge a conservative
        # new-credit stress buffer based on all inherited lenders, without posting it.

        headroom=max(0,int(Fraction(ocf)*Fraction(rules["alpha"] if rules else cfg["max_debt_service_share"]))-claim-risk_buffer)
        if rules:
            assert renew.window and book and 'flex18' in cap
            active,past=assets20(state,f,month)
            interest=legacy+sum(dues(x,month)[1]+x['unpaid_interest_yen'] for x in existing)
            obs=stock20(cap['opening_cash_yen'],cash,reserve,strict,min(cap_cost,capital_self),
                        active,current_debt+inherited_by[f],past+interest,rules)
            obs.update(C3=average(history,3,benchmark[f]),C12=average(history,12,benchmark[f]),
                       count20=min(len(credit['history'].get(f,[])),rules['window']),past20=past,interest20=interest)
            stock=obs['S'] if rules['stock'] else 0
        if renew.window:
            free=renew.balance(credit,f) if audit['clean'] else 0
            audit['ticket']=free
        for kind in ("working","investment"):
            term,rate=contract_terms(cfg,kind)
            # Cash-flow screening remains with the lender. Renewals retain their own gate.
            applied=need[kind] if cfg[kind] and (kind=="working" or ocf>0) else 0
            renewable=applied if ocf>0 else 0
            cost=Fraction(1,term)+rate
            limit=max(0,headroom//cost) if not distress else 0
            candidate=min(applied,limit)
            charge=candidate*cost
            if renew.window:
                ask=min(free,renewable) if kind=="working" or renew.common else 0
                long_cost=Fraction(1,refi_term)+refi_rate
                rollover=min(ask,headroom//long_cost) if not distress else 0
                room_before=headroom
                free-=rollover
                ordinary=0
                if supply['band']=='normal' and not distress:
                    ordinary=min(applied-ask,(headroom-rollover*long_cost)//cost)
                if rules:
                    free+=rollover
                    rollover,ordinary,flow=limits20(headroom,stock,ask,applied-ask,long_cost,cost,supply['band']=='normal',distress)
                    free-=rollover
                    obs.update(flow20=flow,stock20=stock,room20=headroom)
                    stock=max(0,stock-rollover-ordinary)
                candidate=limit=rollover+ordinary
                charge=rollover*long_cost+ordinary*cost
            elif audit and kind=="working" and not distress:
                ask=min(audit["ticket"],renewable,gap)
                if ask and headroom:
                    long_cost=Fraction(1,refi_term)+refi_rate
                    rollover=min(ask,headroom//long_cost)
                    ordinary=min(applied-ask,(headroom-rollover*long_cost)//cost)
                    candidate=limit=rollover+ordinary
                    charge=rollover*long_cost+ordinary*cost
            headroom-=min(headroom,-(-charge.numerator//charge.denominator))
            eligible[f,kind]=candidate
            decisions.append(dict(industry=f,purpose=kind,available_cash_yen=cash,operating_need_yen=op,
                 investment_need_yen=cap_cost,operating_reserve_yen=reserve,legacy_interest_yen=legacy,
                 scheduled_debt_service_yen=scheduled,legacy_debt_yen=inherited_by[f],opening_new_principal_yen=current_debt,
                 legacy_debt_risk_buffer_yen=risk_buffer,ocf_proxy_yen=ocf,self_financed_yen=internal_work if kind=="working" else min(capital_self,cap_cost),
                 financing_gap_yen=need[kind],applied_yen=applied,borrower_cap_yen=limit,
                 missed_constraint=distress,monthly_rate=str(rate),term_months=term))
            if renew.window:
                decisions[-1].update(refi_request=ask,refi_limit=rollover,ordinary_request=applied-ask)
            if rules:decisions[-1].update(obs)
            if book:decisions[-1]["legacy_principal_due_yen"]=book["principal"][f]
            if operating_plan is not None:
                decisions[-1].update(legacy_operating_need_yen=work[f], total_operating_payment_yen=sum(expenses.values()),
                    expected_receipts_yen=sum(receipts.values()), projected_cash_trough_yen=min(
                        (x["before_receipt_yen"] for x in timing),default=available),
                    own_after_debt_yen=available, own_reserved_for_operations_yen=min(available,reserve),
                    own_investment_budget_yen=capital_self)
                if kind=="working":
                    if audit:
                        if renew.window:decisions[-1].update(audit)
                        else:ask=min(audit["ticket"],renewable,gap)
                        if not renew.window:decisions[-1].update(**audit,refi_request=ask,ordinary_request=applied-ask,refi_limit=min(ask,limit))
                    decisions[-1]["cash_path"]=timing
    if staged and not renew.window:renew.restrict(supply,decisions,eligible)
    import home_g as hg
    if hg.active:eligible['HH','housing']=hg.active['bid24'] if hg.projects else hg.review(credit,groups,month,supply)
    pool=supply['credit_capacity_yen']
    if hg.projects:pool=hg.active['free24']
    quota=hg.split(pool,eligible)
    if hg.projects:__import__('renew23').admit(quota,decisions,eligible)
    if hg.active:hg.active['approved']=quota.pop(('HH','housing'))
    if renew.window:
        for w,i in zip(decisions[::2],decisions[1::2]):
            f=w['industry']
            a,b=(f,'working'),(f,'investment')
            move=min(eligible[a]-quota[a],quota[b])
            quota[a]+=move;quota[b]-=move
    if rules:used20=Counter()
    for r in decisions:
        key=r["industry"],r["purpose"]
        n=quota[key]
        assert 0<=n<=eligible[key]<=r["applied_yen"]
        if staged:r["percent"]=supply["percent"]
        r.update(approved_yen=n,executed_yen=n,unapplied_yen=r["financing_gap_yen"]-r["applied_yen"],
                rejected_yen=r["applied_yen"]-n,
                reason="disabled or nonpositive operating capacity" if r["financing_gap_yen"]>r["applied_yen"] else
                "borrower repayment limits" if eligible[key]<r["applied_yen"] else
                "shared bank limit" if n<eligible[key] else "")
        if renew.window:
            renew.take(credit,r,n)
            if rules:
                f=r['industry']
                if r['purpose']=='working':
                    room=r['room20']
                else:
                    room=used20[f]
                cost=Fraction(1,r['term_months'])+Fraction(r['monthly_rate'])
                charge=r['refi_draw']*long_cost+r['ordinary_draw']*cost
                used20[f]=max(0,room-(-(-charge.numerator//charge.denominator)))
                used20[f,'stock']+=n
                r.update(closing_room20=used20[f],closing_stock20=max(0,(r['S'] if rules['stock'] else 0)-used20[f,'stock']),
                         added_approved=max(0,r['approved_yen']-r['flow20']),added_draw=max(0,n-r['flow20']))
            if r['rejected_yen']:
                r['reason']='bank stop' if supply['band'] in ('stop','boundary') else 'bank capacity' if n<eligible[key] else 'partial purpose or unused limit' if supply['band']=='partial' and r['refi_request']<r['applied_yen'] else 'borrower'
            if r.get('paired_reduction'):r['reason']='builder order not matched'
        elif "ticket" in r:renew.consume(book,r,n)
        if staged and supply["band"]!="normal":
            assert n==r.get("refi_draw",0)
        if not n:continue
        loan=dict(loan_id=f"L{credit['next_id']:06d}",industry=r["industry"],purpose=r["purpose"],
             issued_month=month,issued_yen=n,principal_yen=n,term_months=r["term_months"],monthly_rate=r["monthly_rate"],
             unpaid_interest_yen=0,delinquent_principal_yen=0,missed_months=0)
        amount=r.get("refi_draw",0)
        if amount:
            tag=loan["loan_id"]
            r["renewal_loan_id"]=tag
            credit["loans"].append(dict(loan,issued_yen=amount,principal_yen=amount,term_months=refi_term,
                                        monthly_rate=str(refi_rate),refi_draw=amount))
            credit["next_id"]+=1
            if n==amount:
                r["loan_id"]=tag
                continue
            loan.update(loan_id=f"L{credit['next_id']:06d}",issued_yen=n-amount,principal_yen=n-amount)
        credit["next_id"]+=1
        credit["loans"].append(loan)
        r["loan_id"]=loan["loan_id"]
    supply.update(applied_yen=sum(r["applied_yen"] for r in decisions),
                  approved_yen=sum(quota.values()),executed_yen=sum(quota.values()))
    if staged:
        check=bank_limits(stocks,equity,reserves,existing_at_open,cfg)
        renew.stage(check)
        assert check["band"]==supply["band"] and supply["executed_yen"]<=min(check["credit_capacity_yen"],supply["credit_capacity_yen"])
    return credit,decisions,supply

def credit_tx(template,index,industry,amount,mode,loan_id,phase=65):
    outgoing=mode=="credit_draw"
    return dict(template,tx_id=f"B{index+1:05}",reference_tx_id=loan_id,loan_id=loan_id,
         item=mode,payer="BANK" if outgoing else "NFC",recipient="NFC" if outgoing else "BANK",
         amount_yen=amount,category="current" if mode in ("credit_interest_cash","credit_interest_accrued") else "financial",
         settlement=mode,phase=phase,data_class="C",io_cell="",buying_industry=industry,
         supply_industry="",gdp_component="",instrument="",tax_treatment="")

def service(credit,available,month,post):
    output=[]
    for x in credit["loans"]:
        f=x["industry"];tag=x["loan_id"]
        due,interest=dues(x,month)
        opening=x["principal_yen"]
        owed=x["unpaid_interest_yen"]
        paid_past=min(available(f),owed);post(f,paid_past,"credit_interest_recovery",tag)
        paid=min(available(f),interest);post(f,paid,"credit_interest_cash",tag)
        unpaid=interest-paid
        post(f,unpaid,"credit_interest_accrued",tag)
        principal_paid=min(available(f),due);post(f,principal_paid,"credit_principal",tag)
        import renew
        if renew.window:
            x.update(normal_paid=principal_paid if not (x['missed_months'] or unpaid or due!=principal_paid) else 0,paid_month=month)
        x["principal_yen"]-=principal_paid
        x["unpaid_interest_yen"]=owed-paid_past+unpaid
        x["delinquent_principal_yen"]=due-principal_paid
        missed=bool(x["unpaid_interest_yen"] or x["delinquent_principal_yen"])
        x["missed_months"]=x["missed_months"]+1 if missed else 0
        output.append(dict(**x,opening_principal_yen=0 if month==x["issued_month"] else opening,
             draw_yen=x["issued_yen"] if month==x["issued_month"] else 0,
             principal_due_yen=due,principal_paid_yen=principal_paid,interest_due_yen=interest,
             interest_paid_yen=paid,prior_interest_paid_yen=paid_past,
             remaining_months=max(0,x["term_months"]-(month-x["issued_month"]))))
    return output

