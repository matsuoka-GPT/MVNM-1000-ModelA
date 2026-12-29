"""Four deliveries with fixed-price material balances and simultaneous services."""
from engine import *
from extensions import *
from finance import Funding,adjusted_interest
from fractions import Fraction
from dynamic_policy import make_plan, scale_input, shock_parts
from refinement import inventory_goal, proportional_restart
from revision import buyer_rates, funding_due
from structure import revised_plan
from financial_reconstruction import rebuild, classify
from fiscal_rev1 import OPTIONS, TAX_IDS, BENEFIT_IDS, assess, extra_issue
from labor_policy import setup as labor_setup, prepare as labor_prepare, contract_amount, income_multiplier, COMP, TAX
from price_policy import (accounts as nominal_accounts, affordable_units, current_price, decision, feedback as price_feedback, household_quantity, invoice, quantity)
from audited_constraints import input_kind, reserve_own_use
from capital_policy import open_capital, plan_orders, allocated_legs
from credit_policy import prepare_credit,service,credit_tx

GOODS=F[:2]
SERVICES=F[2:]

def payroll_limit(wallet,t,n,rows):
    # Restrict net cash outflow only. Credit tagged for investment stays usable.
    def fits(x):
        pay,get=wallet.parts(t,x)
        for f,v in pay.items():
            reserve=max(0,rows[f]['payroll_hold']-wallet.credit_unused['working'][f])
            room=max(0,wallet.usable(f)-reserve)
            if t.get('capital_order'):room+=wallet.credit_unused['investment'][f]
            if v-get.get(f,0)>room:return False
        return True
    if fits(n):return n
    lo,hi=0,n
    while lo<hi:
        mid=(lo+hi+1)//2
        if fits(mid):lo=mid
        else:hi=mid-1
    for f,v in wallet.parts(t,n-lo)[0].items():rows[f]['deferred']+=v
    return lo


def retained_parts(q, yen, tax, weights):
    # Preserve the original invoice (including rounding), and attach duty to imports.
    units=spread(q,weights)
    assert q or not (yen or tax)
    return units,spread(yen,units),spread(tax,units)

def retained_limit(q, yen, tax, room):
    def cost(v):
        return round(Fraction(yen*v,q)) + tax*v//q if q else 0
    lo,hi=0,q
    while lo<hi:
        mid=(lo+hi+1)//2
        if cost(mid)<=room:lo=mid
        else:hi=mid-1
    return lo,cost(lo)

def retained_plan(rows,weights,price,capital,wallet,payrows,phase,duty=0):
    caps={f:s['initial'] for f,s in capital.items()}
    hold={f:max(0,payrows[f]['payroll_hold']-wallet.credit_unused['working'][f]) for f in F}
    plans={};reserved=Counter()
    for j,t in enumerate(rows):
        if t['payer']!='NFC' or t['buying_industry'] or t['settlement']!='cash':continue
        assert t['recipient']!='NFC' and t['category']=='capital'
        parent=t['tx_id']
        n=weights[j];amount=invoice(n,price(t))
        units,bills,taxes=retained_parts(n,amount,duty,caps)
        group=plans[parent]={}
        for f,u in units.items():
            own=max(0,wallet.usable(f)-reserved[f])
            room=max(0,own-hold[f])
            y,tax=bills[f],taxes[f]
            a,b=retained_limit(u,y,tax,own)
            q,v=retained_limit(u,y,tax,room)
            reserved[f]+=v
            payrows[f]['deferred']+=b-v
            group[f]=dict(parent=parent,child=parent+'-A-'+f,buyer=f,phase=phase,
                product=t['io_cell'].split('/')[1],supplier=t['recipient'],want=u,bill=y,duty=tax,
                parent_units=n,parent_yen=amount,parent_tax=duty,own=own,hold=hold[f],room=room,
                earmarked=wallet.credit_unused['investment'][f],cash_cut=y+tax-b,hold_cut=b-v,
                funded=q,budget=v,allocated=0,received=0,paid=0,tax_paid=0)
        weights[j]=sum(z['funded'] for z in group.values())
    return plans

def retained_deliver(t,n,group,price,wallet,payrows,post):
    split=spread(n,{f:z['funded'] for f,z in group.items()}) if n else dict.fromkeys(group,0)
    done=0
    for f,z in group.items():
        v=split[f];z['allocated']=v
        assert v<=z['funded']
        if not v:continue
        u,y,tax=z['want'],z['bill'],z['duty']
        room=max(0,wallet.usable(f)-z['hold'])
        q=min(v,retained_limit(u,y,tax,room)[0])
        z['received']=q
        if q:
            amount=round(Fraction(y*q,u))
            assert amount>0
            post(dict(t,tx_id=z['child'],buying_industry=f),q,amount)
            z['paid']=amount
            done+=q
    return done

def build_actual(config=None,state=None,month=1):
    config=config or {}
    classified=config.get('Input_Characteristic_Classification',False)
    source,allocation=revised_plan(ref("monthly_transaction_plan"),
        config.get('Institutional_Allocation_Revision',False),
        config.get('Financial_Capital_Allocation_Revision',False))
    source, revised_finance = rebuild(source, ref('financial_counterpart_matrix'))
    allocation.extend(revised_finance)
    fulfillment=[]
    effective=[]; restart_log=[]
    templates=defaultdict(list)
    for t in source:
        if t["io_cell"]:templates[t["io_cell"]].append(t)
    basis={r["sector"]:val(r,"month_output_yen") for r in read("industry_baseline")}
    d={(r["supplier"],r["buyer"]):val(r,"month_yen") for r in read("domestic_io_matrix")}
    m={(r["product"],r["buyer"]):(val(r,"border_month_yen"),val(r,"tax_month_yen")) for r in read("import_io_matrix")}
    final=read("final_demand")
    pricing=config.get("pricing")
    prices=dict.fromkeys(F,Fraction(1))
    old_prices=state.get("price_signals",{}) if state else {}
    import_index=Fraction(pricing["import_index"]) if pricing else Fraction(1)
    price_rows=[]
    if pricing:
        for f in F:
            prev=old_prices.get(f,{})
            signals={k:Fraction(prev[k]) for k in ("demand","inventory","cost") if k in prev}
            prices[f],data=decision(Fraction(prev.get("index","1")),signals,pricing,pricing["mechanisms"])
            price_rows.append(dict(industry=f,import_index=float(import_index),**data))
    import b4
    premium=b4.quote(source,prices)
    def price(t):
        if b4.active and b4.retail(t):return prices[t["supply_industry"]]+premium[t["supply_industry"]]
        if t.get("capital_order") and t["io_cell"].endswith("/border_month_yen"):
            return import_index
        return current_price(t,prices,import_index) if pricing else Fraction(1)
    opening=ref("initial_inventory")
    raw={(r["product_group"],r["industry"]):val(r,"opening_yen") for r in opening if r["inventory_type"]=="materials"}
    finished={r["industry"]:val(r,"opening_yen") for r in opening if r["inventory_type"]=="finished_goods" and r["industry"] in GOODS}
    inventory_open={}
    if state:
        inventory_open={(r["industry"],r["product"],r["type"]):r for r in state["inventory"]}
        raw={(p,i):val(r,"closing_units") for (i,p,k),r in inventory_open.items() if k=="materials"}
        finished={i:val(r,"closing_units") for (i,p,k),r in inventory_open.items() if k=="finished"}
        for r in opening:
            key=(r["industry"],r["product_group"],r["inventory_type"])
            if key in inventory_open:r["opening_yen"]=inventory_open[key]["closing_units"]
    raw_initial=raw.copy();finished_initial=finished.copy()
    dynamics=config.get("dynamics")
    feedback=state.get("dynamic_feedback",{}) if state else {}
    investment=config.get("investment")
    capital=capital_rows=None
    orders={}
    if investment:
        capital,capital_rows=open_capital(state,basis,investment,month)
    plant={f:r["fixed_capacity_units"] for f,r in capital_rows.items()} if capital_rows else basis
    planning=make_plan(plant,d,finished,feedback,dynamics) if dynamics else {}
    if capital_rows and not feedback:
        for f,r in planning.items():
            r["forecast_units"]=basis[f]
    revisions=dynamics.get("revisions",{}) if dynamics else {}
    if revisions.get("A"):
        from dynamic_policy import planned_quantity
        for f in finished:
            shipment_reference=sum(v for (i,j),v in d.items() if i==f and i!=j)
            shipment_reference+=sum(val(r,"domestic_month_yen") for r in final
                                    if r["product"]==f and r["use"]!="inventory_change")
            initial=next(val(r,"opening_yen") for r in ref("initial_inventory") if
                         r["industry"]==f and r["inventory_type"]=="finished_goods")
            # Shipment-proxy forecast excludes intra-industry self use if observable.
            prev=feedback.get(f,{})
            external=max(0,planning[f]["forecast_units"]-prev.get("self_use",d[f,f])) if prev else shipment_reference
            r=planning[f]
            target=inventory_goal(initial,shipment_reference,external) if dynamics.get("inventory_adjustment") else initial
            wish,qty=planned_quantity(plant[f],prev.get("plan",basis[f]),r["forecast_units"],finished[f],target,dynamics["speed"])
            r.update(finished_target_units=target,coverage_months=float(Fraction(initial,shipment_reference)),
                     shipment_reference_units=shipment_reference,target_demand_units=external,wanted_units=wish,
                     plan_units=qty if prev else plant[f])
    import npk
    if npk.active:npk.prepare(npk.active,source,price,invoice)
    if investment:
        orders=plan_orders(capital,capital_rows,basis,source,templates,price,state,investment)
        for f,r in capital_rows.items():
            plan=planning[f]
            prev=feedback.get(f,{})
            unconstrained=planned_quantity(max(plan["wanted_units"],prev.get("plan",basis[f])),prev.get("plan",basis[f]),
                plan["forecast_units"],finished.get(f,0),plan["finished_target_units"],dynamics["speed"])[1]
            r.update(unlimited_plan_units=unconstrained if prev else basis[f], fixed_limited_plan_units=plan["plan_units"])
    labor=config.get("labor")
    prior_labor=state.get("labor_state") if state else None
    labor_state=None
    labor_rows=[];labor_events=[];labor_counts={}
    household_multiplier=Fraction(1)
    if labor is not None:
        industry_cash={r["industry"]:val(r,"closing_yen") for r in state["industry_liquidity"]}
        labor_state,labor_rows,labor_events,labor_counts=labor_prepare(prior_labor,planning,industry_cash,month,labor,plant if investment else None)
        if labor.get("employment"):
            for r in labor_rows:
                f=r["industry"]
                if f in planning:planning[f]["plan_units"]=min(planning[f]["plan_units"],r["combined_capacity_units"])
        weights=labor_setup()["sizes"]
        response=income_multiplier(prior_labor.get("income") if prior_labor else {},labor,weights)
        household_multiplier=sum(weights[h]*response[h] for h in weights)/sum(weights.values())
    demand_rows=[]
    household_rows=[]
    adjustment=bool(dynamics and dynamics.get("production_adjustment"))
    multiplier=Fraction(dynamics["multiplier"]) if dynamics else Fraction(1)
    def inputs(value,buyer,k):
        if adjustment:
            value=scale_input(value,basis[buyer],planning[buyer]["plan_units"])
        return quarter(value,k)
    def raw_target(i,j):
        val=d[i,j]+sum(m[i,j])
        if dynamics and dynamics.get("inventory_adjustment"):
            return round(scale_input(val,basis[j],planning[j]["plan_units"])*Fraction(dynamics["raw_coverage"]))
        return quarter(val,0)
    financial=state["financial"] if state else ref("financial_counterpart_matrix")
    stocks={(r["instrument_id"],r["holder"],r["issuer"]):val(r,"opening_yen") for r in financial}
    cash={p:stocks[("bank_transaction_deposit",p,"BANK")] for p in ("HH","NFC","OFI","NPISH","ROW")}
    cash.update(BANK=stocks["cb_reserves","BANK","CB"],G=stocks["government_deposit","G","CB"])
    snapshot=dict(cash)
    wallet=IndustryCash(cash["NFC"]) if config.get("industry_cash") else None
    if state and wallet:
        wallet.open={r["industry"]:val(r,"closing_yen") for r in state["industry_liquidity"]}
        wallet.balance=dict(wallet.open);wallet.low=dict(wallet.open)
        assert sum(wallet.open.values())==cash["NFC"]
    bank_equity=next((val(r) for r in state["balance_sheet"] if r["sector"]=="BANK" and r["side"]=="equity"),0) if state else 0
    funding=Funding(stocks["bank_time_deposit","ROW","BANK"],stocks["treasury_bills","ROW","G"],cash["BANK"],bank_equity)
    import row_secondary as secondary
    desk=secondary.Secondary(stocks,source)
    term_stock=stocks["bank_time_deposit","ROW","BANK"]
    financing=[]; obligations=[]; replenishment=[]
    timely=config.get('Timely_ROW_Financing', False)
    individual=config.get('Individual_Procurement_Constraint', False)
    procurement=[]; propagation=[]
    if secondary.manage>=2:
        secondary.budget(cash['ROW'],sum(v for (k,h,i),v in stocks.items() if k.startswith('payable:') and i=='ROW'),sum(val(t)-secondary.d43(t) for t in source if t['payer']=='ROW' and t['recipient']!='ROW' and t['settlement']=='cash'))
    import distribution2 as dist
    term_used=0
    tx=[];batches=[];constraints=[];inventory=[];cash_limits=[];stats=Counter();industry=defaultdict(Counter)
    import probe
    import sync6
    payrows={}
    def emit(template,n,phase,exact=False,units=None,index=Fraction(1),joint=None):
        nonlocal term_used
        if 'S' in dist.mode and template['settlement']=='arrears_payment' and template['item'] in dist.COMP:
            template=dict(template,gdp_component='',io_cell='',item='wage' if template['item']=='wage' else 'contribution_recovery')
        if not n and not units:return 0
        due=funding_due(template['payer'],template['settlement'],phase,timely)
        financing_start=len(financing)
        opening_row=cash['ROW']
        draw=sale=additional=0
        opening_peer=cash.get(template['recipient'])
        opening_jgb=desk.balance-desk.used
        if config.get("row_financing") and due:
            # Model design: estimated BANK-issued yen time deposit is callable at par
            # for at most one quarter of the inherited holding this month.
            draw=credit_limit(n-cash["ROW"],term_stock-term_used,max(0,term_stock//4-term_used))
            if draw:
                term_used+=draw
                cash["ROW"]+=draw
                fid=f"B{len(tx)+1:05}"
                tx.append(dict(template,tx_id=fid,item="time_deposit_redemption",payer="ROW",recipient="BANK",
                    amount_yen=draw,category="financial",settlement="conversion",phase=phase,data_class="C",
                    reference_tx_id=template["tx_id"],io_cell="",supply_industry="",buying_industry="",gdp_component="",instrument=""))
                financing.append(dict(tx_id=fid,holder="ROW",issuer="BANK",amount_yen=draw,
                    remaining_term_deposit_yen=term_stock-term_used,settlement="same-bank yen liability conversion"))
        if state and due and n>cash["ROW"]:
            deposits=sum(cash[p] for p in ("HH","NFC","NPISH","OFI","ROW"))
            if sv.joint:
                deposits=sv.base(cash,stocks,term_used)
                want=min(n-cash["ROW"],max(0,min(funding.initial_reserves//100,bank_equity//4)-funding.bills_used-desk.used))
            sale=funding.bill_amount(want if sv.joint else n-cash["ROW"],cash["BANK"],deposits)
            if sv.joint:
                sv.events.append(dict(type="sale",R=cash["BANK"],D=deposits,wish=n-cash["ROW"],cap=want,amount=sale,after=deposits+sale))
            if sale:
                cash["ROW"]+=sale
                fid=f"B{len(tx)+1:05}"
                tx.append(dict(template,tx_id=fid,item="secondary_treasury_bill_sale",payer="ROW",recipient="BANK",
                    amount_yen=sale,category="financial",settlement="bill_sale",phase=phase,data_class="C",
                    reference_tx_id=template["tx_id"],io_cell="",supply_industry="",buying_industry="",gdp_component="",instrument=""))
                financing.append(dict(tx_id=fid,holder="ROW",issuer="G",amount_yen=sale,
                    remaining_term_deposit_yen=term_stock-term_used,settlement="BANK purchase / term stock separately shown"))
        if desk.bid and due and n>cash["ROW"]:
            deposits=sum(cash[p] for p in ("HH","NFC","NPISH","OFI","ROW"))
            if sv.joint:
                deposits=sv.base(cash,stocks,term_used)
                want=min(n-cash["ROW"],max(0,min(funding.initial_reserves//100,bank_equity//4)-funding.bills_used-desk.used))
                if desk_g and desk_g.life:
                    want=min(want,sum(r['principal'] for r in sv.eligible(desk_g)))
            additional=desk.buy(want if sv.joint else n-cash["ROW"],funding,cash["BANK"],deposits)
            if sv.joint:
                sv.events.append(dict(type="additional",R=cash["BANK"],D=deposits,wish=n-cash["ROW"],cap=want,amount=additional,after=deposits+additional))
            if additional:
                cash["ROW"]+=additional
                fid=f"B{len(tx)+1:05}"
                if sv.joint and desk_g and desk_g.life:sv.transfer(desk_g,additional,fid)
                tx.append(dict(template,tx_id=fid,item="secondary_jgb_sale",payer="ROW",recipient="BANK",
                    amount_yen=additional,category="financial",settlement="jgb_sale",phase=phase,data_class="C",
                    source="rev3-A secondary book value",reference_tx_id=template["tx_id"],io_cell="",
                    supply_industry="",buying_industry="",gdp_component="",instrument=""))
                financing.append(dict(tx_id=fid,holder="ROW",issuer="G",amount_yen=additional,
                    remaining_term_deposit_yen=term_stock-term_used,settlement="secondary JGB",
                    jgb_remaining=desk.balance-desk.used,combined_used=funding.bills_used+desk.used))
        r=dict(template,tx_id=f"B{len(tx)+1:05}",amount_yen=n,phase=phase,reference_tx_id=template["tx_id"])
        for record in financing[financing_start:]:
            record.update(phase=phase,payment_tx_id=r['tx_id'],reference_tx_id=template['tx_id'],
                          payment_due_yen=n,deposit_before_financing_yen=opening_row,
                          term_month_limit_yen=term_stock//4,term_used_yen=term_used,
                          bill_month_limit_yen=max(0,min(funding.initial_reserves//100,funding.equity//4)),
                          bills_used_yen=funding.bills_used)
        if joint:
            other,offset=joint
            assert all(not x['buying_industry'] and not x['supply_industry'] and x['settlement']=='cash' for x in (template,other))
            before={f:wallet.usable(f) for f in F}
            gross,received,debit=simultaneous(offset,n+offset,cash['ROW'],before,wallet.weights)
            net=gross-offset
            assert 0<=net<=cash['ROW'] and sum(received.values())-sum(debit.values())==net
            # Atomic two-leg transfer. No gross credit to either wallet.
            for f in F:
                wallet.balance[f]+=received[f]-debit[f]
                wallet.low[f]=min(wallet.low[f],wallet.balance[f])
                assert wallet.usable(f)>=0
            wallet.income.update(received);wallet.expense.update(debit)
            cash['ROW']-=net;cash['NFC']+=net
            secondary.trace.append(dict(sequence=len(secondary.trace)+1,posted_before=len(tx),
                payment_id=r['tx_id'],ref=template['tx_id'],phase=phase,item=r['item'],mode='cash',
                payer='ROW',recipient='NFC',request=n+offset,opening=opening_row,term=draw,bills=sale,jgb=additional,
                available=cash['ROW']+net,limit=gross,paid=gross,miss=n-net,post=cash['ROW'],
                peer_open=opening_peer,peer_post=cash['NFC'],jgb_open=opening_jgb,jgb_close=desk.balance-desk.used,
                bills_left=funding.bills-funding.bills_used,cap_left=min(funding.initial_reserves//100,bank_equity//4)-funding.bills_used-desk.used,
                reserves=cash['BANK'],deposits_after_purchase=sum(cash[i] for i in ('HH','NFC','NPISH','OFI','ROW'))))
            if net<n:
                cash_limits.append(dict(phase=phase,reference_tx_id='R01021',item=r['item'],payer='ROW',recipient='NFC',
                    requested_yen=n+offset,realized_yen=gross,unmet_yen=n-net,cause='joint settlement'))
            r.update(amount_yen=gross,paired_yen=offset,free_before=before,row_free=cash['ROW']+net)
            tx.append(r)
            tx.append(dict(other,tx_id=f'B{len(tx)+1:05}',reference_tx_id='R01022',amount_yen=offset,phase=62,paired_yen=offset))
            return gross
        if template['tx_id']=='R00607' and hg.projects:
            r['repair23'],n=__import__('renew23').deliver(units,n,True,tx,source[0],cash,phase)
            r.update(settlement='accrual',arrears_instrument='construction_due',amount_yen=n)
        if r["settlement"] in ("cash","arrears_payment"):
            p,q=r["payer"],r["recipient"]
            limit=n if p==q else min(n,cash.get(p,n))
            if wallet:limit=wallet.maximum(r,limit)
            if p=='NFC' and payrows:
                if phase<61 and r['item'] in ('private_gfcf_incl_housing','import_private_gfcf_incl_housing'):
                    limit=payroll_limit(wallet,r,limit,payrows)
                if phase==61 and r['item']=='wage':
                    f=r['buying_industry']
                    payrows[f]['payroll_free']=wallet.usable(f,'working')
            house=template['tx_id']=='R00607' and 'G' in dist.mode
            if house:limit=n if hg.projects else hg.funding(n,cash['HH'],hg.active)
            if exact and limit!=n and (not state or phase<61):
                if p=="BANK" and state:
                    from model_boundary import require_bank_payment
                    require_bank_payment(state, tx, phase, n, limit, (credit_bank or {}).get("credit_capacity_yen", 0))
                raise ValueError(("committed delivery funding",p,n,limit))
            if p=="ROW":
                actual=limit if units is None else invoice(affordable_units(units,index,limit),index)
                secondary.trace.append(dict(sequence=len(secondary.trace)+1,posted_before=len(tx),
                    payment_id=r['tx_id'] if actual else "",ref=template['tx_id'],phase=phase,item=r['item'],
                    mode=r['settlement'],payer=p,recipient=q,request=n,opening=opening_row,term=draw,
                    bills=sale,jgb=additional,available=cash[p],limit=limit,paid=actual,miss=n-limit,
                    post=cash[p]-actual,peer_open=opening_peer,peer_post=opening_peer+actual if opening_peer!=None else None,
                    jgb_open=opening_jgb,jgb_close=desk.balance-desk.used,bills_left=funding.bills-funding.bills_used,
                    cap_left=min(funding.initial_reserves//100,funding.equity//4)-funding.bills_used-desk.used,
                    reserves=cash['BANK'],deposits_after_purchase=sum(cash[i] for i in ('HH','NFC','NPISH','OFI','ROW'))))
            if limit<n:
                cash_limits.append(dict(phase=phase,reference_tx_id=template["tx_id"],item=template["item"],
                    payer=p,recipient=q,requested_yen=n,realized_yen=limit,unmet_yen=n-limit,
                    cause="available transaction deposits"))
            if units is not None and not (exact and "-A-" in template["tx_id"]):
                units=affordable_units(units,index,limit)
                n=invoice(units,index)
                if wallet and p=='NFC' and not r['buying_industry'] and n<limit:
                    # Largest-remainder shares need not decrease with the total.
                    billed=n
                    while n:
                        debit,credit_part=wallet.parts(r,n)
                        if all(y<=wallet.usable(f,wallet.purpose(r))+credit_part.get(f,0) for f,y in debit.items()):break
                        assert not exact
                        units=affordable_units(units-1,index,n-1)
                        n=invoice(units,index)
                    if billed!=n:
                        r['invoice_before_recheck']=billed
                        cash_limits.append(dict(phase=phase,reference_tx_id=template['tx_id'],item=template['item'],
                            payer=p,recipient=q,requested_yen=billed,realized_yen=n,unmet_yen=billed-n,cause='integer shares'))
                if not units:return 0
            else:
                n=limit
                if not n:return 0
            if house:
                if hg.projects:r['repair23'],n=__import__('renew23').deliver(units,n,True,tx,source[0],cash,phase)
                else:hg.deliver(n,tx,source[0],cash,phase)
                r['tx_id']=f'B{len(tx)+1:05}'
            received=sync6.receipt(r,n)
            if wallet:
                bef=dict(wallet.balance)
                wallet.update(r,received)
                if bef!=wallet.balance or 'G' in (p,q):probe.log.append(dict(type='timeline',phase_id=phase,item=r['item'],payer=p,recipient=q,amount=n,before=bef,after_wallet=dict(wallet.balance),government=cash['G']))
            r["amount_yen"]=n
            if p!=q:
                if p in cash:cash[p]-=n
                if q in cash and not (q=="BANK" and r.get("contract") and r["category"]=="financial"):cash[q]+=received
                if (p=="G" or p=="CB") and q not in ("BANK","CB","G"):cash["BANK"]+=n
                if (q=="G" or q=="CB") and p not in ("BANK","CB","G"):cash["BANK"]-=received
            if r["supply_industry"]:industry[r["supply_industry"]]["cash_sales"]+=received
        if template['tx_id']=='R00608' and hg.projects:
            n=r['amount_yen']=invoice(units,Fraction(hg.active['index23']))
            index=Fraction(hg.active['index23'])
            r['repair23'],n=__import__('renew23').deliver(units,n,False,tx,source[0],cash,phase)
            r['amount_yen']=n
        if units is not None:r.update(reference_units=units,price_index=float(index))
        tx.append(r)
        return n if units is None else units
    import owner
    buyers=owner.Budget(source,templates,price,invoice,month) if 'I' in dist.mode else None
    def account_funds():
        return dict(cash,**{f:wallet.usable(f,'working') for f in F})

    shared_trace=[]
    shared={}
    def separate(i,col,qty,weights,phase,duty=0):
        rows=templates.get(f'Y/{i}/private_gfcf_incl_housing/{col}_month_yen',[])
        if not qty or not any(t['payer']=='NFC' and not t['buying_industry'] and t['settlement']=='cash' for t in rows):
            return qty,weights
        parts=list(weights) if weights is not None else apportion(qty,[abs(val(t)) for t in rows])
        assert sum(parts)==qty
        plans=retained_plan(rows,parts,price,capital,wallet,payrows,phase,duty)
        shared.update(plans)
        for g in plans.values():shared_trace.extend(g.values())
        return sum(parts),parts
    def pay_leg(t,v,phase):
        def post(child,q,amount):
            assert emit(child,amount,phase,True,q,price(child))==q
        if t['tx_id'] in shared:
            group=shared[t['tx_id']]
            if t['io_cell'].endswith('/import_tax_month_yen'):
                due=0
                for f,z in group.items():
                    tax=z['duty']*z['received']//z['want'] if z['want'] else 0
                    if tax:post(dict(t,tx_id=t['tx_id']+'-A-'+f,buying_industry=f),tax,tax)
                    z['tax_paid']=tax
                    due+=tax
                assert v==due
                return due
            return retained_deliver(t,v,group,price,wallet,payrows,post)
        return emit(t,invoice(v,price(t)),phase,False,v,price(t))

    def cell(id,amount,phase,exact=False,weights=None):
        if amount==0:return 0
        rows=templates[id]
        assert rows,(id,amount)
        if buyers and id in buyers.alloc:
            weights=buyers.alloc[id]
            amount=min(amount,sum(weights))
            if not amount:return 0
        split=apportion(amount,weights if weights is not None else [abs(val(r)) for r in rows])
        if not pricing:return sum(emit(t,v,phase,exact) for t,v in zip(rows,split))
        if shared and any(t["tx_id"] in shared for t in rows):
            assert not exact
            return sum(pay_leg(t,v,phase) for t,v in zip(rows,split) if v)
        return sum(emit(t,invoice(v,price(t)),phase,exact,v,price(t)) for t,v in zip(rows,split) if v)
    def charge(cid, quantity, accounts, weights=None):
        if not quantity:return
        rows=templates[cid]
        if buyers and cid in buyers.alloc:
            weights=buyers.alloc[cid]
            quantity=min(quantity,sum(weights))
            if not quantity:return
        for t,n in zip(rows,apportion(quantity,weights if weights is not None else [abs(val(r)) for r in rows])):
            if t['settlement']!='cash':continue
            n=invoice(n,price(t)) if pricing else n
            payer=t['payer']
            if payer!='NFC' or not wallet:
                if payer!=t['recipient'] and payer in cash:accounts[payer]+=n
                continue
            pay,get=wallet.parts(t,n)
            for f,v in pay.items():
                accounts[f]+=max(0,v-(get.get(f,0) if payer==t['recipient'] else 0))

    def rates(charges):
        available={f:wallet.usable(f,"working") for f in F} if wallet and config.get("credit") else (
            wallet.balance if wallet else {})
        return buyer_rates(charges,dict(cash,**available))

    def goods_cells(i,j,values):
        return zip((f'D/{i}/{j}',f'M/{i}/{j}/border_month_yen',f'M/{i}/{j}/tax_month_yen'),values)

    def budget_goods(orders,phase):
        if buyers:
            cells={cid:v for (i,j),vs in orders.items() for cid,v in goods_cells(i,j,vs)}
            approved,_=buyers.fund(cells,account_funds(),phase,'goods' if phase%10==0 else 'other')
            return {(i,j):[approved[cid] for cid,_ in goods_cells(i,j,vs)] for (i,j),vs in orders.items()}
        initial={j:Counter() for j in F}
        for (i,j),values in orders.items():
            for cid,n in goods_cells(i,j,values):charge(cid,n,initial[j])
        scale=rates(initial)
        planned={key:[int(n*scale[key[1]]) for n in values] for key,values in orders.items()}
        for j in F:
            procurement.append(dict(phase=phase,industry=j,stage='materials' if phase!=49 else 'replenishment',
               requested_yen=sum(initial[j].values()),funding_ratio=float(scale[j]),
               accounts='; '.join(f'{a}:{n}' for a,n in sorted(initial[j].items()) if n)))
        return planned

    def memo(item,v,p="NFC"):
        if v:
            r=dict(source[0],tx_id=f"B{len(tx)+1:05}",item=item,amount_yen=v,payer=p,recipient=p,settlement="stock",
                   category="statistical",phase=99,data_class="C",instrument="",reference_tx_id="",io_cell="",
                   supply_industry="",buying_industry="",gdp_component="",tax_treatment="")
            tx.append(r)
    government_funding=[]
    tax_rows=[]
    bond=next(t for t in source if t["item"]=="net_JGB_issue")
    issued=0
    monthly_bond_limit=val(bond)
    if state:
        monthly_bond_limit=min(monthly_bond_limit,cash["BANK"]//10)
    import sovereign as sv
    desk_g=sv.Desk(state,stocks,month,bond,cash) if sv.mode!='C0' else None
    if desk_g and sv.joint:desk_g.live_base=lambda:sv.base(cash,stocks,term_used)
    if desk_g:monthly_bond_limit=desk_g.cap
    handled=set()
    for r in source:
        if r["io_cell"] or int(r["phase"])>1:
            continue
        n=val(r)
        if r["item"]=="net_JGB_issue":
            if desk_g:continue
            n=monthly_bond_limit
            issued=emit(r,n,0,True)
        elif OPTIONS["benefits"] and r["tx_id"] in BENEFIT_IDS:
            key="payable:"+r["tx_id"]
            if r["tx_id"]=="R01017":n=int(sum(__import__("aid5").due))
            prior=stocks.get((key,"HH","G"),0)
            start_cash=cash["G"]
            gap=max(0,prior+n-start_cash)
            top_up=0 if desk_g else extra_issue(gap,issued,monthly_bond_limit,cash["BANK"])
            if desk_g:
                top_up=desk_g.issue(gap,r["tx_id"],emit)
                issued=desk_g.used
            elif top_up:
                issued+=emit(bond,top_up,0,True)
            repaid=emit(dict(r,settlement="arrears_payment",category="financial",arrears_instrument=key),prior,0)
            from labor_policy import check_recovered
            check_recovered(prior,repaid)
            paid=emit(r,n,0)
            unpaid=n-paid
            if unpaid:
                tx.append(dict(r,tx_id=f"B{len(tx)+1:05}",amount_yen=unpaid,settlement="accrual",
                               reference_tx_id=r["tx_id"],phase=0))
            handled.add(key)
            government_funding.append(dict(template_id=r["tx_id"],opening_arrears_yen=prior,
                initial_cash_yen=start_cash,additional_funding_request_yen=gap,extra_bond_yen=top_up,
                bond_issued_ltd_month_yen=issued,bond_month_limit_yen=monthly_bond_limit,
                prior_arrears_repaid_yen=repaid,benefit_entitlement_yen=n,benefit_cash_yen=paid,
                new_arrears_yen=unpaid,closing_arrears_yen=prior-repaid+unpaid,
                remaining_government_cash_yen=cash["G"]))
        else:
            emit(r,n,0,True)
    if desk_g:
        desk_g.redeem(emit)
        if sv.joint and desk_g.life:
            desk.balance=sum(r["principal"] for r in desk_g.rows if r["holder"]=="ROW")+desk.used
    import probe
    probe.budget(dict(globals(),**locals()))
    import lifecycle as lc
    book=None
    credit=credit_decisions=credit_bank=None
    procurement_estimate=[]
    debt_service=[]
    def credit_post(f,n,mode,loan):
        if not n:return
        if mode=="credit_draw":
            wallet.balance[f]+=n
            cash["NFC"]+=n
        elif mode!="credit_interest_accrued":
            assert n<=wallet.usable(f)
            wallet.balance[f]-=n
            cash["NFC"]-=n
            wallet.low[f]=min(wallet.low[f],wallet.balance[f])
        tx.append(credit_tx(source[0],len(tx),f,n,mode,loan,2 if mode=="credit_draw" else 65))
    if config.get("credit"):
        from collections import Counter as CC
        working=CC()
        # Stocks already held and known domestic/import paths cap the material budget.
        for i in F:
            for j in F:
                tag=input_kind(i,j)
                if tag not in ("T1","T2"):continue
                domestic=sum(inputs(d[i,j],j,k) for k in range(4))
                border=sum(inputs(m[i,j][0],j,k) for k in range(4))
                tax=sum(inputs(m[i,j][1],j,k) for k in range(4))
                needs=max(0,domestic+border+tax-raw.get((i,j),0))
                a,b,c=apportion(needs,[domestic,border,tax])
                cap=(finished.get(i,0)+planning[i]["plan_units"]) if tag=="T2" else planning[i]["plan_units"]
                for cid,n in goods_cells(i,j,(min(a,cap),b,c)):
                    charge(cid,n,working)
        for t in source:
            if t["payer"]=="NFC" and t["settlement"]=="cash" and t["item"] in COMP:
                f=t["buying_industry"]
                if f in F:working[f]+=contract_amount(t,labor_counts,labor_state["index"])
        from working_capital import procurement as forecast_procurement, receipt_plan
        def raw_inputs(i,j,k):
            return tuple(inputs(n,j,k) for n in (d[i,j],*m[i,j]))

        def estimated_cost(i,j,values):
            charges=Counter()
            for cid,n in goods_cells(i,j,values):
                charge(cid,n,charges)
            return charges

        raw_targets={(i,j):raw_target(i,j) for i in GOODS for j in F}
        mix={(i,j):(d[i,j],*m[i,j]) for i in GOODS for j in F}
        production={f:planning[f]["plan_units"] for f in F}
        # Goods remaining after the prior observed use of finished goods are
        # available for production/replenishment in the next forecast phase.
        final_take={}
        for i in GOODS:
            baseline=sum(val(r,"domestic_month_yen") for r in final
                         if r["product"]==i and r["use"]!="inventory_change")
            final_take[i]=state.get("credit_state",{}).get("goods_final_units",{}).get(i,baseline)
        reserves={i:sum(inputs(d[i,j],j,0) for j in F) for i in GOODS}
        payments,procurement_estimate,outside=forecast_procurement(
            raw,finished,raw_inputs,production,raw_targets,mix,reserves,final_take,quarter,
            estimated_cost,bool(revisions.get("C")),{p:n for p,n in cash.items() if p!="NFC"})

        expenses={f:Counter() for f in F}
        composition={f:Counter() for f in F}
        for phase,f,stage,yen in payments:
            expenses[f][phase]+=yen
            composition[f][stage]+=yen
        def add_commitment(t,yen,phase,stage):
            pay,get=wallet.parts(t,yen)
            for f,n in pay.items():
                due=max(0,n-get.get(f,0))
                expenses[f][phase]+=due
                composition[f][stage]+=due

        for t in source:
            if t["payer"]!="NFC" or t["settlement"]!="cash":
                continue
            if t["item"] in COMP:
                add_commitment(t,contract_amount(t,labor_counts,labor_state["index"]),61,"employment")
            elif (not t["io_cell"] and int(t["phase"])>1
                  and t["category"]=="current"
                  and t["item"] not in TAX
                  and t.get('parent_tx_id')!='R01025'
                  and t["item"] not in ("nonfinancial_loan_interest","corporate_income_tax_nonfinancial")):
                if not ('D' in dist.mode and t['item']=='corporate_dividends'):add_commitment(t,val(t),62,"commitments")

        receipts=receipt_plan(state.get("credit_state",{}).get("external_final_receipts",[]), outside,
            min(Fraction(1),multiplier),
            {f:min(Fraction(1),Fraction(production[f],basis[f])) for f in F},
            lambda cid:"/private_consumption/" in cid)
        operating={f:(expenses[f],receipts[f]) for f in F}
        if lc.mode!="B0":
            book=lc.plan(state,stocks,source,month,wallet,config["credit"],bank_equity,cash["BANK"],working)
        if probe.prevent:
            for f in F:expenses[f][111]=sum(v for u,v in expenses[f].items() if 10<=u<=11)
        live=stocks
        if sv.joint:
            live=dict(stocks)
            for h in ('HH','NFC','NPISH','OFI','ROW'):live['bank_transaction_deposit',h,'BANK']=cash[h]
            live['bank_time_deposit','ROW','BANK']-=term_used
        import home_g as hg
        if hg.active:hg.plan(source,price,cash['HH'],state.get('credit_state',{}))
        if hg.projects:
            hg.active.update(base_house=sum(val(t) for t in source if t['tx_id'] in ('R00607','R00608')),plan24=production['F2'],cap24=planning['F2']['capacity_units'],
                base24=basis['F2'],io24=sum(invoice(d[i,'F2'],prices[i])+sum(m[i,'F2']) for i in F),
                wages24=composition['F2']['employment'],other24=state.get('credit_state',{}).get('other24'),expenses24=sum(v for k,v in expenses['F2'].items() if k!=111))
        credit,credit_decisions,credit_bank=prepare_credit(state,live,wallet.balance,working,capital_rows,
                      month,config["credit"],bank_equity,cash["BANK"],operating,book)
        if hg.projects:__import__('renew23').prepay(tx,cash,wallet,month)
        if labor_state:
            payrows={r['industry']:r for r in credit_decisions if r['purpose']=='working'}
            for r in payrows.values():r.update(payroll_hold=0,payroll_free=0,deferred=0)
            for t in source:
                if t['payer']=='NFC' and t['item']=='wage' and t['settlement']=='cash':
                    prior=stocks.get(('payable:'+t['tx_id'],'HH','NFC'),0)
                    payrows[t['buying_industry']]['payroll_hold']+=prior+contract_amount(t,labor_counts,labor_state['index'])
        for row in credit_decisions:
            row.update({k+"_payment_yen":composition[row["industry"]][k] for k in
                        ("materials","services","replenishment","employment","commitments")})
        for row in credit_decisions:
            f=row["industry"];purpose=row["purpose"];n=row["executed_yen"]
            if n:
                renewal=row.get("refi_draw",0)
                if renewal:credit_post(f,renewal,"credit_draw",row["renewal_loan_id"])
                if n>renewal:credit_post(f,n-renewal,"credit_draw",row["loan_id"])
                wallet.credit_unused[purpose][f]+=n
        if sv.joint:
            created=sum(r["executed_yen"] for r in credit_decisions)
            assert created<=credit_bank["liquidity_limit_yen"]
            sv.events.append(dict(type='credit',R=cash['BANK'],D=credit_bank['opening_deposits_yen'],amount=created,cap=credit_bank['liquidity_limit_yen']))
            credit_bank['opening_deposits_yen']=sum(v for (k,h,i),v in stocks.items() if k in ('bank_transaction_deposit','bank_time_deposit') and i=='BANK')
        # Reprice the already chosen equipment mix against the purchase budget.
        from capital_policy import fund_equipment
        for row in credit_decisions:
            if row["purpose"]!="investment":continue
            f=row["industry"]
            schedule=[t for group in templates.values() for t in group if t.get("capital_order") and t["buying_industry"]==f]
            budget=row["own_investment_budget_yen"]+row["executed_yen"]
            row["order_budget_yen"]=budget
            funded,diagnosis=fund_equipment(capital_rows[f]["order_request_units"],budget,schedule,price)
            assert diagnosis["committed_budget_yen"]<=budget
            orders.update(funded)
            capital_rows[f].update(diagnosis)
            row["order_committed_yen"]=diagnosis["committed_budget_yen"]
    for k in range(4):
        phase=(k+1)*10
        if sv.split:sv.treasury.fund(desk_g,k,emit,tx)
        batch_offset=len(tx)
        opening_raw=raw.copy();opening_finished=finished.copy();before=cash.copy()
        plan={f:quarter(planning[f]["plan_units"] if planning else basis[f],k) for f in F}
        used=Counter();goods_orders=Counter()
        # Goods ordered net of opening materials, taking domestic/import composition from the IO.
        # A common affordability ratio reserves cash before selecting any supplier.
        requested={}
        for i in GOODS:
            for j in F:
                dom=inputs(d[i,j],j,k);mb,mt=(inputs(q,j,k) for q in m[i,j])
                required=dom+mb+mt
                short=lot_need(required,raw[i,j])
                requested[i,j]=apportion(short,[dom,mb,mt])
        budget_cost=Counter();industry_budget=Counter()
        for (i,j),(dom,mb,mt) in requested.items():
            for cid,a in ((f"D/{i}/{j}",dom),(f"M/{i}/{j}/border_month_yen",mb),(f"M/{i}/{j}/tax_month_yen",mt)):
                if a:
                    parts=templates[cid]
                    for t,n in zip(parts,apportion(a,[abs(val(s)) for s in parts])):
                        if t["settlement"]=="cash" and t["payer"]!=t["recipient"]:
                            budget_cost[t["payer"]]+=n
                        if state and wallet and t["settlement"]=="cash":
                            pay,get=wallet.parts(t,n)
                            industry_budget.update({f:max(0,v-(get.get(f,0) if t["payer"]==t["recipient"] else 0)) for f,v in pay.items()})
        ratio=min([Fraction(1),*(Fraction(cash.get(p,c),c) for p,c in budget_cost.items() if c)])
        if state and wallet:
            ratio=min([ratio,*(Fraction(wallet.balance[f],n) for f,n in industry_budget.items() if n)])
        planned=budget_goods(requested,phase) if individual else {
            key:[int(v*ratio) for v in values] for key,values in requested.items()}
        if revisions.get("C"):
            # Imported goods retain the gross, planned IO delivery limit. Fill
            # domestic rationing from that unused channel only before production.
            supplementary={}
            for i in GOODS:
                demand={j:planned[i,j][0] for j in F}
                allot=spread(min(sum(demand.values()),finished[i]),demand)
                for j in F:
                    border=inputs(m[i,j][0],j,k)
                    duty=inputs(m[i,j][1],j,k)
                    extra=min(max(0,border-requested[i,j][1]),demand[j]-allot[j])
                    supplementary[i,j]=(extra,extra*duty//border if border else 0)
        for i in GOODS:
            doms={j:planned[i,j][0] for j in F}
            allocated=spread(min(sum(doms.values()),finished[i]),doms)
            for j in F:
                dom=cell(f"D/{i}/{j}",allocated[j],phase)
                mb=cell(f"M/{i}/{j}/border_month_yen",planned[i,j][1],phase)
                # Duties follow the delivered border value.
                planned_border=requested[i,j][1]
                tax=cell(f"M/{i}/{j}/tax_month_yen",requested[i,j][2]*mb//planned_border if planned_border else 0,phase)
                added=dom+mb+tax
                raw[i,j]+=added;finished[i]-=dom
                goods_orders[i,j]=added
                if individual and (dom<requested[i,j][0] or mb<requested[i,j][1]):
                    propagation.append(dict(subperiod=k+1,buyer=j,supplier=i,planned_domestic=requested[i,j][0],
                         funded_domestic=doms[j],allocated_domestic=allocated[j],delivered_domestic=dom,
                         planned_import=requested[i,j][1],funded_import=planned[i,j][1],delivered_import=mb))
                stats["domestic_input"]+=dom;stats["imports"]+=mb;stats["tax"]+=tax
        if revisions.get("C"):
            residual={j:Counter() for j in F}
            for (i,j),(n,tax) in supplementary.items():
                charge(f"M/{i}/{j}/border_month_yen",n,residual[j])
                charge(f"M/{i}/{j}/tax_month_yen",tax,residual[j])
            if buyers:
                extra_orders=budget_goods({ij:[0,*pair] for ij,pair in supplementary.items()},phase)
                supplementary={ij:vs[1:] for ij,vs in extra_orders.items()}
            limit=dict.fromkeys(F,1) if buyers else rates(residual)
            for (i,j),(requested_extra,tax) in supplementary.items():
                n=cell(f"M/{i}/{j}/border_month_yen",int(requested_extra*limit[j]),phase)
                duty=cell(f"M/{i}/{j}/tax_month_yen",tax*n//requested_extra if requested_extra else 0,phase)
                raw[i,j]+=n+duty
                goods_orders[i,j]+=n+duty
                stats.update(imports=n,tax=duty)
                if requested_extra:restart_log.append(dict(subperiod=k+1,industry=j,supplier=i,
                    event="additional import within IO envelope",requested_units=requested_extra,delivered_units=n))
        original_plan=dict(plan)
        full={(i,j):[inputs(v,j,k) for v in (d[i,j],*m[i,j])] for i in F for j in F}
        if buyers:
            cells={cid:v for (i,j),vs in full.items() if i in SERVICES and input_kind(i)=='T1' for cid,v in goods_cells(i,j,vs)}
            buyers.materials(full,opening_raw,input_kind,GOODS,plan)
            approved,limits=buyers.fund(cells,account_funds(),phase+1,'essential')
            plan=buyers.operations(plan,limits,phase)
            for (i,j),vs in full.items():
                if plan[j]==original_plan[j]:continue
                if i in SERVICES and input_kind(i)=='T1':
                    full[i,j]=[approved[cid] for cid,_ in goods_cells(i,j,vs)]
                else:
                    full[i,j]=[v*plan[j]//original_plan[j] for v in vs]
        material_snapshot=dict(raw)
        # Fixed-coefficient feasibility, descending to compatible service levels.
        output=dict(plan)
        hits=defaultdict(set)
        def amount(full,j,x):
            return (full*x)//plan[j] if plan[j] else 0
        for j in F:
            for i in GOODS:
                req=sum(full[i,j])
                if input_kind(i,j)=="T2" and req and raw[i,j]<req:
                    output[j]=min(output[j],input_cap(plan[j],req,raw[i,j]));hits[j].add("materials")
        material_cap=dict(output)
        starting_iter=0
        legacy_candidate=None
        alternate=False
        anchored=False
        slow_feasible=None
        slow_iterations=0
        for iteration in range((8192 if investment else 512) if individual else 128):
            candidate=dict(output)
            service_need=Counter();funds=Counter();wallet_funds=Counter()
            charges={j:Counter() for j in F}
            for i in SERVICES:
                if classified and input_kind(i)!="T1":continue
                for j in F:
                    dom=amount(full[i,j][0],j,output[j]);service_need[i]+=dom
                    for cid,v in ((f"D/{i}/{j}",dom),*((f"M/{i}/{j}/{key}",amount(x,j,output[j])) for key,x in zip(("border_month_yen","tax_month_yen"),full[i,j][1:]))):
                        if individual:charge(cid,v,charges[j])
                        if v and not individual:
                            ts=templates[cid]
                            for r,q in zip(ts,apportion(v,[abs(val(t)) for t in ts])):
                                if r["settlement"]=="cash" and r["payer"]!=r["recipient"]:funds[r["payer"]]+=q
                                if state and wallet and r["settlement"]=="cash":
                                    pay,get=wallet.parts(r,q)
                                    wallet_funds.update({f:max(0,v-(get.get(f,0) if r["payer"]==r["recipient"] else 0)) for f,v in pay.items()})
                if service_need[i]>output[i]:
                    own_reserved=reserve_own_use(output,i,{j:amount(full[i,j][0],j,output[j]) for j in F}) if anchored else None
                    if own_reserved is not None:
                        for j,n in own_reserved.items():
                            candidate[j]=min(candidate[j],n);hits[j].add("simultaneous services")
                        continue
                    for j in F:
                        if d[i,j]:
                            candidate[j]=min(candidate[j],output[j]*output[i]//service_need[i]);hits[j].add("simultaneous services")
            affordable=min([Fraction(1),*(Fraction(cash.get(p,c),c) for p,c in funds.items() if c)])
            if state and wallet:
                affordable=min([affordable,*(Fraction(wallet.balance[f],v) for f,v in wallet_funds.items() if v)])
            scale=rates(charges) if individual else dict.fromkeys(F,affordable)
            if individual and iteration==0:
                for j in F:
                    procurement.append(dict(phase=phase+1,industry=j,stage='services',
                        requested_yen=sum(charges[j].values()),funding_ratio=float(scale[j]),
                        accounts='; '.join(f'{a}:{n}' for a,n in sorted(charges[j].items()) if n)))
            for j in F:
                if scale[j]<1:
                    candidate[j]=min(candidate[j],int(output[j]*scale[j]));hits[j].add("service funding")
            probe.log.append(dict(type='iteration',q=k+1,it=iteration,total=sum(output.values()),next_total=sum(candidate.values())))
            if candidate==output:
                if revisions.get("C") and not alternate and not all(output.values()):
                    requirements={(i,j):full[i,j][0] for i in SERVICES if input_kind(i)=="T1" for j in F}
                    seed=proportional_restart(material_cap,plan,requirements)
                    if any(seed.values()) and seed!=output:
                        legacy_candidate=dict(output)
                        output=seed
                        starting_iter=iteration+1
                        alternate=True
                        continue
                if legacy_candidate is not None and sum(output.values())<sum(legacy_candidate.values()):
                    output=legacy_candidate
                if not anchored and not all(output.values()) and any(material_cap.values()):
                    legacy_candidate=dict(output)
                    output=dict(material_cap)
                    anchored=True
                    continue
                if investment and investment.get("audit_E") and iteration>=512 and not anchored and slow_feasible is None:
                    slow_feasible=dict(output)
                    slow_iterations=iteration+1
                    output=dict(material_cap)
                    anchored=True
                    continue
                if slow_feasible is not None and sum(output.values())<sum(slow_feasible.values()):
                    output=slow_feasible
                break
            output=candidate
        else:
            if slow_feasible is None:
                raise ValueError("simultaneous service solve did not converge")
            output=slow_feasible
        output=probe.check(dict(globals(),**locals()))
        if revisions.get("C"):
            for j in F:
                restart_log.append(dict(subperiod=k+1,industry=j,event="simultaneous production",
                  planned_units=plan[j],material_cap_units=material_cap[j],delivered_units=output[j],
                  **(dict(slow_convergence_iterations=slow_iterations,chosen_over_legacy=bool(
                        slow_feasible is not None and sum(output.values())>sum(slow_feasible.values())))
                     if investment and investment.get("audit_E") else {}),
                  iterations=iteration+1,alternate_seed=alternate,alternate_start_iteration=starting_iter,
                  raw_F0_units=material_snapshot["F0",j],raw_F1_units=material_snapshot["F1",j],
                  opening_F0_finished=opening_finished["F0"],opening_F1_finished=opening_finished["F1"],
                  cash_yen=wallet.balance[j],binding="; ".join(sorted(hits[j]))))
        service_used=Counter()
        for i in F:
            for j in F:
                if i in GOODS:
                    use=amount(sum(full[i,j]),j,output[j])
                    if input_kind(i,j)=="T4":use=min(use,raw[i,j])
                    assert raw[i,j]>=use
                    raw[i,j]-=use
                elif not classified or input_kind(i)=="T1":
                    dom=cell(f"D/{i}/{j}",amount(full[i,j][0],j,output[j]),phase+1,True)
                    mb=cell(f"M/{i}/{j}/border_month_yen",amount(full[i,j][1],j,output[j]),phase+1,True)
                    tax=cell(f"M/{i}/{j}/tax_month_yen",amount(full[i,j][2],j,output[j]),phase+1,True)
                    use=dom+mb+tax
                    service_used[i]+=dom
                    stats["domestic_input"]+=dom;stats["imports"]+=mb;stats["tax"]+=tax
                else:continue
                used[i,j]=use
                industry[j]["used"]+=use
                constraints.append(dict(subperiod=k+1,industry=j,product=i,input_used=use,
                    required_at_plan=sum(full[i,j]),basis="2015 acquisition-valued units"))
        if classified:
            optional={(i,j):[amount(v,j,output[j]) for v in full[i,j]]
                      for i in SERVICES if input_kind(i)!="T1" for j in F}
            funded=budget_goods(optional,phase+1)
            for i in SERVICES:
                if input_kind(i)=="T1":continue
                demand={j:funded[i,j][0] for j in F}
                allocations=spread(min(sum(demand.values()),output[i]),demand)
                for j in F:
                    border_cap=funded[i,j][1]
                    dom=cell(f"D/{i}/{j}",allocations[j],phase+1)
                    mb=cell(f"M/{i}/{j}/border_month_yen",border_cap,phase+1)
                    tax=cell(f"M/{i}/{j}/tax_month_yen",funded[i,j][2]*mb//border_cap if border_cap else 0,phase+1)
                    use=dom+mb+tax
                    service_used[i]+=dom
                    used[i,j]=use
                    industry[j]["used"]+=use
                    stats.update(domestic_input=dom,imports=mb,tax=tax)
                    fulfillment.append(dict(subperiod=k+1,industry=j,product=i,input_class=input_kind(i),
                        requested_yen=sum(optional[i,j]),delivered_yen=use,
                        unfulfilled_yen=sum(optional[i,j])-use,contract_debt_yen=0))
            for row in constraints:
                if row["subperiod"]==k+1:
                    fulfillment.append(dict(subperiod=k+1,industry=row["industry"],product=row["product"],
                        input_class=input_kind(row["product"],row["industry"]),requested_yen=row["required_at_plan"],
                        delivered_yen=row["input_used"],unfulfilled_yen=row["required_at_plan"]-row["input_used"],
                        contract_debt_yen=0))
        if buyers:
            plan=original_plan
            buyers.alloc.clear()
        available={i:finished[i]+output[i] if i in GOODS else output[i]-service_used[i] for i in F}
        assert min(available.values())>=0
        demand_offset=len(demand_rows)
        sold=Counter();needed=Counter()
        final_details={}
        funded_final={}
        if dynamics:
            for r in final:
                i,u=r["product"],r["use"]
                if u=="inventory_change":continue
                gross=[]
                hh_paths=[]
                for col in ("domestic_month_yen","border_month_yen","import_tax_month_yen"):
                    cid=f"Y/{i}/{u}/{col}"
                    qty=quarter(val(r,col),k)
                    ts=templates.get(cid,[])
                    weights=None
                    if investment:
                        weights=allocated_legs(templates,cid,k,orders)
                        if weights is not None:qty=sum(weights)
                    if npk.active and u==npk.PRIVATE and any(t['payer']==npk.P for t in ts):
                        if weights is None:weights=apportion(qty,[abs(val(t)) for t in ts])
                        weights=npk.adjust(npk.active,ts,weights,price,invoice,k)
                        qty=sum(weights)
                    if hg.active and u==npk.PRIVATE and any(t['tx_id']=='R00607' for t in ts):
                        qty=hg.order(ts,weights,price)
                    base_qty=qty
                    shock_qty=qty
                    income_qty=qty
                    if qty and u=="private_consumption" and (multiplier!=1 or pricing or household_multiplier!=1):
                        weights=shock_parts(__import__("family12").final_parts(qty,ts),multiplier,
                                            [t["payer"]=="HH" and "private_consumption" in t["item"] for t in ts])
                        shock_qty=sum(weights)
                        if household_multiplier!=1:
                            weights=[round(n*household_multiplier) if t["payer"]=="HH" and "private_consumption" in t["item"] else n
                                     for t,n in zip(ts,weights)]
                        income_qty=sum(weights)
                        if pricing and pricing.get("household") and col=="domestic_month_yen":
                            weights=[household_quantity(n,price(t),pricing["elasticity"][i])
                                     if t["payer"]=="HH" and "private_consumption" in t["item"] else n for t,n in zip(ts,weights)]
                        qty=sum(weights)
                    gross.append((qty,weights))
                    if pricing and u=="private_consumption":
                        hh_paths.append((base_qty,shock_qty,income_qty,qty))
                final_details[i,u]=gross
                if pricing and u=="private_consumption":
                    household_rows.append(dict(subperiod=k+1,industry=i,
                       benchmark_units=sum(z[0] for z in hh_paths),after_shock_units=sum(z[1] for z in hh_paths),
                       after_income_units=sum(z[2] for z in hh_paths),desired_units=sum(z[3] for z in hh_paths)))
            charges={key:Counter() for key in final_details}
            for (i,u),items in final_details.items():
                for col,(qty,weights) in zip(("domestic_month_yen","border_month_yen","import_tax_month_yen"),items):
                    if qty:
                        if weights is None:charge(f"Y/{i}/{u}/{col}",qty,charges[i,u])
                        elif investment and u=="private_gfcf_incl_housing":
                            charge(f"Y/{i}/{u}/{col}",qty,charges[i,u],weights)
                        else:
                            for t,n in zip(templates[f"Y/{i}/{u}/{col}"],weights):
                                if n and t["settlement"]=="cash":charges[i,u][t["payer"]]+=invoice(n,price(t)) if pricing else n
            funded_final=rates(charges)
        for i in F:
            rows={r["use"]:r for r in final if r["product"]==i and r["use"]!="inventory_change"}
            wants={u:quarter(val(r,"domestic_month_yen"),k) for u,r in rows.items()}
            if dynamics:
                wants={u:final_details[i,u][0][0] for u in rows}
            carry_reserve=0
            if i in GOODS and investment and investment.get("audit_D"):
                following=(k+1)%4
                # Cover the next delivery's projected, still-uncovered essential domestic input orders.
                needs=Counter()
                for buyer in F:
                    if input_kind(i,buyer)!="T2":continue
                    legs=[inputs(v,buyer,following) for v in (d[i,buyer],*m[i,buyer])]
                    if sum(legs):
                        needs[buyer]=apportion(max(0,sum(legs)-raw[i,buyer]),legs)[0]
                carry_reserve=min(available[i],sum(needs.values()))
                restart_log.append(dict(subperiod=k+1,industry=i,event="next essential domestic shipment",
                    gross_available_units=available[i],next_required_units=sum(needs.values()),reserved_units=carry_reserve,
                    final_available_units=available[i]-carry_reserve))
            shared.clear()
            independent=investment and payrows and pricing and dynamics
            if independent and npk.PRIVATE in rows:
                legs=final_details[i,npk.PRIVATE]
                legs[0]=separate(i,'domestic',*legs[0],phase+2)
                wants[npk.PRIVATE]=legs[0][0]
            allot=spread(min(sum(wants.values()),available[i]-carry_reserve),wants)
            for u,r in rows.items():
                amount_requested=wants[u]
                if dynamics:
                    ((_,dw),(want_border,bw),(want_tax,tw))=final_details[i,u]
                else:
                    want_border=quarter(val(r,"border_month_yen"),k)
                    want_tax=quarter(val(r,"import_tax_month_yen"),k)
                    dw=bw=tw=None
                prior_count=len(tx)
                dom=cell(f"Y/{i}/{u}/domestic_month_yen",allot[u],phase+2,weights=dw)

                if independent and u==npk.PRIVATE and want_border:
                    prefix=f'Y/{i}/{u}/'
                    tax_rows14=templates.get(prefix+'import_tax_month_yen',[])
                    tax_pos=[j for j,t in enumerate(tax_rows14) if t['payer']=='NFC' and not t['buying_industry'] and t['settlement']=='cash']
                    if tax_pos:
                        tw=list(tw) if tw is not None else apportion(want_tax,[abs(val(t)) for t in tax_rows14])
                        assert len(tax_pos)==1
                    want_border,bw=separate(i,'border',want_border,bw,phase+2,tw[tax_pos[0]] if tax_pos else 0)
                    if tax_pos:
                        border,=[shared[t['tx_id']] for t in templates[prefix+'border_month_yen'] if t['tx_id'] in shared]
                        j=tax_pos[0]
                        shared[tax_rows14[j]['tx_id']]=border
                        tw[j]=sum(z['duty']*z['funded']//z['want'] for z in border.values() if z['want'])
                        want_tax=sum(tw)
                mb=cell(f"Y/{i}/{u}/border_month_yen",want_border,phase+2,weights=bw)
                tax_id=f"Y/{i}/{u}/import_tax_month_yen"
                tax_due=want_tax*mb//want_border if want_border else 0
                if investment and tw is not None and bw is not None and u=="private_gfcf_incl_housing":
                    border_templates=templates[f"Y/{i}/{u}/border_month_yen"]
                    requested_import=Counter()
                    for template,n in zip(border_templates,bw):
                        key=template["buying_industry"] if template.get("capital_order") else ""
                        requested_import[key]+=n
                    received_import=Counter()
                    for t in tx[prior_count:]:
                        if not t["io_cell"].endswith("/border_month_yen"):continue
                        key=t["buying_industry"] if t.get("capital_order") else ""
                        received_import[key]+=quantity(t)
                    tw=[n*received_import[key]//requested_import[key] if requested_import[key] else 0
                        for t,n in zip(templates[tax_id],tw)
                        for key in [t["buying_industry"] if t.get("capital_order") else ""]]
                    tax_due=sum(tw)
                tax=cell(tax_id,tax_due,phase+2,weights=tw)
                if dynamics:
                    supply_gap=amount_requested-allot[u]
                    funded_gap=max(0,min(supply_gap,int(amount_requested*funded_final[i,u])-allot[u]))
                    demand_rows.append(dict(subperiod=k+1,industry=i,use=u,new_demand_units=amount_requested,
                        accepted_order_proxy_units=dom,realized_sales_units=dom,supply_unfilled_units=supply_gap,
                        funded_supply_gap_units=funded_gap,funding_unfilled_units=allot[u]-dom,
                        cancelled_observed_units=0,confirmed_carry_units=0,
                        import_requested_yen=want_border,import_delivered_yen=mb,demand_multiplier=str(multiplier)))
                if pricing and u=="private_consumption":
                    r=next(r for r in household_rows if r["subperiod"]==k+1 and r["industry"]==i)
                    r.update(realized_units=dom+mb+tax,
                        supply_gap_units=amount_requested-allot[u],
                        funding_gap_units=max(0,r["desired_units"]-(amount_requested-allot[u])-dom-mb-tax),
                        funded_order_proxy_units=min(r["desired_units"],dom+mb+tax+int((amount_requested-allot[u])*funded_final[i,u])),
                        nominal_yen=sum(val(t) for t in tx[prior_count:] if t["io_cell"].startswith("Y/")))
                needed[i]+=amount_requested;sold[i]+=dom
                stats["final"]+=dom+mb+tax;stats["imports"]+=mb;stats["tax"]+=tax
                stats[u]+=dom+mb+tax
            if i in GOODS:finished[i]=available[i]-sold[i]
            else:
                # Nonstorable services and contract production are produced only for actual use.
                # Inputs already used to provide availability are operating costs.
                output[i]=service_used[i]+sold[i]
        if buyers:buyers.finish(output,phase)
        if revisions.get("B"):
            landed=Counter()
            for t in tx[batch_offset:]:
                if t["io_cell"].startswith("D/"):
                    landed[t["supply_industry"],t["buying_industry"]]+=quantity(t)
            desired={}
            for (i,j),actual in landed.items():
                assert actual>=0
            for i in F:
                for j in F:
                    actual=landed[i,j]
                    # Inventory already available to the buyer does not generate a second order.
                    wanted=requested[i,j][0] if i in GOODS else inputs(d[i,j],j,k)
                    desired[i,j]=max(0,wanted-actual) if input_kind(i,j) in ("T1","T2") else 0
            charges={j:Counter() for j in F}
            for (i,j),n in desired.items():charge(f"D/{i}/{j}",n,charges[j])
            # Budget both residual final and intermediate orders against one
            # post-settlement snapshot, without treating postponed amounts as debt.
            all_charges=dict(charges)
            for row in demand_rows[demand_offset:]:
                i,u=row["industry"],row["use"]
                key=(i,u)
                accounts=all_charges[key]=Counter()
                gap=row["supply_unfilled_units"]
                if gap:
                    charge(f"Y/{i}/{u}/domestic_month_yen",gap,accounts)
            funded=rates(all_charges)
            for row in demand_rows[demand_offset:]:
                key=row["industry"],row["use"]
                row["funded_supply_gap_units"]=int(row["supply_unfilled_units"]*funded[key])
            for (i,j),gap in desired.items():
                extra=int(gap*funded[j])
                effective.append(dict(subperiod=k+1,industry=i,buyer=j,kind=input_kind(i,j),
                    observed_units=landed[i,j],new_demand_units=landed[i,j]+gap,
                    funded_supply_gap_units=extra,unfunded_units=gap-extra,
                    forecast_addition_units=extra,deferred_carry_units=0,cancelled_observed_units=0))
        for j in F:
            industry[j]["output"]+=output[j];industry[j]["final_sold"]+=sold[j];industry[j]["final_demand"]+=needed[j]
            batches.append(dict(subperiod=k+1,industry=j,opening_raw_units=sum(opening_raw[i,j] for i in GOODS),
                opening_finished_units=opening_finished.get(j,0),materials_purchased=sum(goods_orders[i,j] for i in GOODS),
                materials_used=sum(used[i,j] for i in GOODS),production=output[j],goods_final_delivery=sold[j] if j in GOODS else 0,
                service_delivered=service_used[j]+sold[j] if j in SERVICES else 0,closing_raw_units=sum(raw[i,j] for i in GOODS),
                closing_finished_units=finished.get(j,0),opening_nfc_cash_yen=before["NFC"],closing_nfc_cash_yen=cash["NFC"],
                binding="; ".join(sorted(hits[j]))))
    if config.get("replenish"):
        all_requests={(i,j):apportion(lot_need(0,raw[i,j],raw_target(i,j)),[d[i,j],*m[i,j]])
                      for i in GOODS for j in F}
        if individual:
            funded=budget_goods({(i,j):[dom,min(mb,quarter(m[i,j][0],0)),mt]
                                  for (i,j),(dom,mb,mt) in all_requests.items()},49)
        for i in GOODS:
            targets={j:raw_target(i,j) for j in F}
            requests={j:apportion(lot_need(0,raw[i,j],targets[j]),[d[i,j],*m[i,j]]) for j in F}
            # Current production and final deliveries have priority. Reserve sufficient
            # finished goods to serve the first domestic shipment next month.
            reserve=planning[i]["finished_target_units"] if dynamics and dynamics.get("inventory_adjustment") and not revisions.get("A") else sum(inputs(d[i,j],j,0) if revisions.get("A") else quarter(d[i,j],0) for j in F)
            doms={j:funded[i,j][0] if individual else requests[j][0] for j in F}
            allot=spread(min(max(0,finished[i]-reserve),sum(doms.values())),doms)
            for j in F:
                dship=cell(f"D/{i}/{j}",allot[j],49)
                mb_cap=funded[i,j][1] if individual else min(requests[j][1],quarter(m[i,j][0],0))
                border=cell(f"M/{i}/{j}/border_month_yen",mb_cap,49)
                tax=cell(f"M/{i}/{j}/tax_month_yen",requests[j][2]*border//requests[j][1] if requests[j][1] else 0,49)
                received=dship+border+tax
                raw[i,j]+=received;finished[i]-=dship
                stats["domestic_input"]+=dship;stats["imports"]+=border;stats["tax"]+=tax
                replenishment.append(dict(product=i,industry=j,target_units=targets[j],domestic_received=dship,
                    foreign_received_yen=border,import_tax_yen=tax,closing_units=raw[i,j],gap_units=max(0,targets[j]-raw[i,j]),
                    reserved_supplier_units=reserve,unfilled_reason="domestic next-delivery reserve / foreign funding and capacity" if raw[i,j]<targets[j] else ""))
    def settle_due(t,n,phase,exact=False):
        rid=t['tx_id']
        assert t['settlement']=='cash' and n>=0 and rid not in current_due
        current_due[rid]=n
        paid=emit(t,n,phase,exact)
        assert 0<=paid<=n
        if paid<n:
            tx.append(dict(t,tx_id=f"B{len(tx)+1:05}",amount_yen=n-paid,
                           settlement="accrual",reference_tx_id=rid,phase=phase))
        return paid

    current_due={}
    def committed_gap(t,v,phase,label):
        if desk_g and t['payer']=='G' and t['recipient']!='G' and v>cash['G']:
            snap=sv.Ledger(state)
            sv.roll(snap,tx)
            desk_g.issue(v-cash['G'],label+t['tx_id'],emit,phase,snap)
    cfc_plan={}
    if state:
        for p in S:
            eligible={"housing","buildings_structures","equipment","defence","biological_resources","intellectual_property"}
            cfc_book=sum(val(r) for r in state["balance_sheet"] if r["sector"]==p and r["side"]=="nonfinancial_asset" and r["item"] in eligible)
            rows={t["tx_id"]:val(t) for t in source if t["payer"]==p and t["gdp_component"]=="cfc"}
            if rows:cfc_plan.update(spread(min(cfc_book,sum(rows.values())),rows))
    # Month-only wages and transfers, once. Product taxes on final sales scale with realized output;
    # the income tax on wages and statutory recurring transfers are fixed-month benchmarks.
    for t in source:
        id=t["io_cell"];name=t["item"]
        if id.startswith("VA/") and name in ("wage","employer_actual_gov","employer_actual_pension","employer_imputed","ordinary_cfc","social_cfc","domestic_vat","other_production_tax","production_subsidy"):
            v=cfc_plan.get(t["tx_id"],val(t))
            j=t["buying_industry"]
            if name in ("domestic_vat","other_production_tax","production_subsidy"):
                v=v*industry[j]["output"]//basis[j]
            if labor_state and name in COMP:v=contract_amount(t,labor_counts,labor_state["index"])
            if pricing and name=="domestic_vat":v=invoice(v,prices[j])
            if name in ('wage','employer_actual_gov','employer_actual_pension','production_subsidy') and t['settlement']=='cash':
                committed_gap(t,v,61,'contract-')
            if "L" in dist.mode and name in dist.COMP:dist.draw(t,v,cash,stocks,tx)
            if b4.active and b4.eligible(t):
                before=v;v=b4.adjust(t,v)
                t=dict(t,b4_base=before)
            if state and t['payer']=='NFC' and t['recipient']=='G' and name in ('domestic_vat','other_production_tax'):
                settle_due(t,v,61,True)
                continue
            paid=emit(t,v,61,True)
            if state and name in ("wage","employer_actual_gov","employer_actual_pension") and paid<v:
                tx.append(dict(t,tx_id=f"B{len(tx)+1:05}",amount_yen=v-paid,settlement="accrual",
                    reference_tx_id=t["tx_id"],phase=61))
    if state:
        for r in financial:
            k=r["instrument_id"]
            if k.startswith("payable:") and val(r,"opening_yen") and k not in handled:
                original=next(t for t in source if t["tx_id"]==k.split(":")[1])
                past=dict(original,settlement="arrears_payment",category="financial",arrears_instrument=k)
                if original['payer']=='NFC' and original['item'] in ('domestic_vat','other_production_tax','inventory_import_tax','loans_legacy_interest','other_bonds_legacy_interest'):
                    past.update(gdp_component='',io_cell='',tax_treatment='')
                committed_gap(past,val(r,'opening_yen'),62,'prior-')
                if past["payer"]=="ROW":emit(past,val(r,"opening_yen"),63)
                else:emit(past,val(r,"opening_yen"),62)
    pair=None
    inventory_paid=None
    for t in source:
        if not t["io_cell"] and int(t["phase"])>1 and t["item"] not in ("corporate_income_tax_nonfinancial","financial_corporation_income_tax"):
            if "D" in dist.mode and t["item"]=="corporate_dividends":continue
            if book and lc.eligible(t):
                lc.pay_interest(book,t,emit)
                continue
            n=val(t)
            if labor_state and t["item"] in TAX:
                reference=sum(val(r) for r in source if r["item"]=="wage" and r["settlement"]=="cash")
                gross=sum(val(r) for r in tx if r["item"]=="wage" and r["settlement"] in ("cash","accrual"))
                n=round(Fraction(n*gross,reference))
            reinvest=secondary.d43(t)
            if reinvest:
                assert n>=reinvest
                tx.append(dict(t,tx_id=f"B{len(tx)+1:05}",amount_yen=reinvest,settlement="accrual",
                    item="external_property_income_reinvested",reference_tx_id=t["tx_id"],
                    arrears_instrument="direct_equity_increment:"+t["tx_id"],
                    asset_liability_effect="direct equity",source="2015 i2 D43; noncash equity",phase=63 if t["payer"]=="ROW" else 62))
                n-=reinvest
            if state and t["item"]=="government_interest":
                holder=t["recipient"]
                eligible={"treasury_bills","jgb","local_bonds"}
                initial=sum(val(r,"opening_yen") for r in ref("financial_counterpart_matrix") if r["issuer"]=="G" and r["holder"]==holder and r["instrument_id"] in eligible)
                current=sum(v for (k,h,i),v in stocks.items() if h==holder and i=="G" and k in eligible)
                if desk_g and hasattr(desk_g,'open_rates'):
                    n=sv.interest(n,initial,current,holder,desk_g.open_rates)
                else:n=adjusted_interest(n,initial,current)
                if desk_g and n>cash['G']:
                    actual=sv.Ledger(state)
                    sv.roll(actual,tx)
                    desk_g.issue(n-cash['G'],t['tx_id'],emit,62,actual)
            if state and t['tx_id']=='R00602':
                assert inventory_paid is not None and t['item']=='inventory_import_tax'
                paid=settle_due(t,inventory_duty(*inventory_paid,n),62)
                continue
            if state and t['tx_id'] in ('R01025-I2','R01025-I3','R01025-I4'):
                assert t['payer']=='NFC' and t['financial_product'] in ('loans','other_bonds')
                settle_due(t,n,62)
                continue
            if state and wallet and t['tx_id']=='R01022':
                assert pair is None and t['payer']=='NFC' and t['recipient']=='ROW'
                pair=t,n
                continue
            if state and wallet and t['tx_id']=='R01021':
                assert pair and n>pair[1]>0 and t['payer']=='ROW' and t['recipient']=='NFC'
                paid=emit(t,n-pair[1],63,joint=pair)
                pair=None
            else:
                paid=emit(t,n,62 if t["payer"]!="ROW" else 63)
            if t['tx_id']=='R00600':
                inventory_paid=paid,n
            if desk_g and t['item']=='government_interest':
                desk_g.rate.append(dict(holder=holder,stock=current,base=initial,interest=n,paid=paid))
                if paid<n:emit(dict(t,settlement='accrual'),n-paid,62)
            if config.get("accrual") and t["payer"]=="ROW":
                due=0 if t['tx_id']=='R01021' else obligation(t["item"],n-paid)
                obligations.append(dict(reference_tx_id=t["tx_id"],item=t["item"],debtor=t["payer"],creditor=t["recipient"],
                   scheduled_yen=n,paid_yen=paid,unsettled_yen=n-paid,carry_yen=due,
                   origin="month 1 closing",due="next contractual payment" if due else "",
                   policy="cash schedule only" if t["item"]=="external_property_income_received" else "conditional; obligation not inferred"))
                if due:
                    tx.append(dict(t,tx_id=f"B{len(tx)+1:05}",amount_yen=due,settlement="accrual",
                                   reference_tx_id=t["tx_id"],phase=64))
    if credit is not None:
        if secondary.manage>=2:
            limit=sum(val(x,'opening_yen') for x in ref('financial_counterpart_matrix') if (x['instrument_id'],x['holder'],x['issuer'])==('bank_time_deposit','ROW','BANK'))
            secondary.close_month(cash,tx,term_stock-term_used,limit,bank_equity,source[0])
        debt_service=service(credit,wallet.usable,month,credit_post)
        for row in credit_decisions:
            f=row["industry"];p=row["purpose"]
            row.update(used_yen=wallet.credit_spent[p][f],unused_yen=wallet.credit_unused[p][f])
            assert row["used_yen"]+row["unused_yen"]==row["executed_yen"]
    for (i,j),opening_amount in raw_initial.items():
        acquired=sum(quantity(r) for r in tx if r["io_cell"] in
                 (f"D/{i}/{j}",f"M/{i}/{j}/border_month_yen",f"M/{i}/{j}/tax_month_yen"))
        consumed=sum(r["input_used"] for r in constraints if r["industry"]==j and r["product"]==i)
        assert opening_amount+acquired-consumed==raw[i,j]
        inventory.append(dict(industry=j,product=i,type="materials",opening_units=opening_amount,added_units=acquired,
                              removed_units=consumed,closing_units=raw[i,j],closing_cost_yen=raw[i,j]))
    valuation=0
    for f in GOODS:
        shipped=finished_initial[f]+industry[f]["output"]-finished[f]
        # Provisional cost rate uses inputs actually consumed and fixed IO compensation/CFC per unit.
        refs=next(r for r in read("industry_baseline") if r["sector"]==f)
        comp=val(refs,"compensation_yen")+val(refs,"cfc_yen")
        production=industry[f]["output"]
        cost=industry[f]["used"]+comp
        available=finished_initial[f]+production
        opening_cost=val(inventory_open[f,f,"finished"],"closing_cost_yen") if state else finished_initial[f]
        avg_cost=Fraction(opening_cost+cost,available) if available else 0
        closing_cost=round(finished[f]*avg_cost)
        valuation+=closing_cost-opening_cost
        inventory.append(dict(industry=f,product=f,type="finished",opening_units=finished_initial[f],added_units=production,
                              removed_units=shipped,closing_units=finished[f],closing_cost_yen=closing_cost))
    for r in opening:
        if r["inventory_type"] in ("work_in_progress","retail_goods"):
            v=val(r,"opening_yen")
            inventory.append(dict(industry=r["industry"],product=r["product_group"],type=r["inventory_type"],opening_units=v,
                      added_units=0,removed_units=0,closing_units=v,closing_cost_yen=v))
    change_raw=sum(raw.values())-sum(raw_initial.values());change_finished=sum(finished.values())-sum(finished_initial.values())
    if not pricing:memo("actual_inventory_cost_change",change_raw+valuation)
    stats["inventory"]=change_raw+change_finished
    stats["book_inventory"]=change_raw+valuation
    if hg.projects:__import__('renew23').classify(tx,stats,industry)
    stats["output"]=sum(r["output"] for r in industry.values())
    stats["used"]=sum(r["used"] for r in industry.values())
    for t in source:
        if not OPTIONS["tax"] and t["item"] in TAX_IDS:
            # Assessment proxy uses realized cash receipts less current cash expenses.
            p=t["payer"]
            positive=max(0,sum(val(r)*((r["recipient"]==p)-(r["payer"]==p)) for r in tx if r["settlement"]=="cash" and r["category"]!="financial" and r["category"]!="capital"))
            ref_positive=max(1,sum(val(r)*((r["recipient"]==p)-(r["payer"]==p)) for r in source if r["settlement"]=="cash" and r["category"] not in ("financial","capital") and r["item"]!=t["item"]))
            emit(t,positive*val(t)//ref_positive,65)
    totals=(stats["output"]-stats["used"]+stats["tax"],stats["final"]+stats["inventory"]-stats["imports"])
    assert totals[0]==totals[1],(totals,stats)
    # Value added income uses actual delivered sales, production changes and specific input costs.
    income=Counter()
    va=read("value_added")
    for j in F:
        v=industry[j]
        wages=sum(val(t) for t in tx if t["buying_industry"]==j and t["gdp_component"]=="compensation")
        cfc=sum(val(t) for t in tx if t["buying_industry"]==j and t["gdp_component"]=="cfc")
        taxes=sum(val(t) for t in tx if t["buying_industry"]==j and t["gdp_component"]=="domestic_tax")-sum(val(t) for t in tx if t["buying_industry"]==j and t["gdp_component"]=="subsidy")
        deliveries=v["used"]
        sold_total=v["final_sold"]+sum(quantity(r) for r in tx if r["io_cell"].startswith(f"D/{j}/"))
        inventory_produced=finished[j]-finished_initial[j] if j in GOODS else 0
        operating=sold_total+inventory_produced-deliveries-wages-cfc-taxes
        hh_share=Fraction(val(next(r for r in read("industry_baseline") if r["sector"]==j),"self_employed"),
                          sum(val(next(r for r in read("industry_baseline") if r["sector"]==j),x) for x in ("self_employed","employees")))
        s12=__import__("labor_policy").setup()
        mixed=round(Fraction(operating*s12["other"][j],sum(s12["pools"][j].values())+s12["other"][j]))
        income.update(wages=wages,cfc=cfc,taxes=taxes,operating_surplus=operating-mixed,mixed_income=mixed)
        v.update(compensation=wages,cfc=cfc,operating_surplus=operating-mixed,mixed_income=mixed)
    income["import_taxes"]=stats["tax"]
    assert sum(income.values())==totals[0]
    nominal={}
    next_prices={}
    if pricing:
        # Market prices value the net physical change of finished stocks;
        # book costs use actual acquisition and accrued production costs.
        nominal=nominal_accounts(tx,inventory,inventory_open,industry,income,d,m,prices,import_index,prices)
        stats["book_inventory"]=nominal["book_change_yen"]
        memo("actual_inventory_cost_change",nominal["book_change_yen"])
        observations=Counter()
        for r in demand_rows:observations[r["industry"]]+=r["realized_sales_units"]+r["funded_supply_gap_units"]
        for r in effective:observations[r["industry"]]+=r["observed_units"]+r["forecast_addition_units"]
        for f in F:
            observations[f]+=sum(quantity(r) for r in tx if r["io_cell"].startswith(f"D/{f}/") and int(r["phase"])==49)
        next_prices=price_feedback(pricing,industry,planning,finished,observations,nominal["costs"],
               {r["sector"]:r for r in read("industry_baseline")},prices,old_prices)
        weights={f:sum(val(t) for t in source if t["supply_industry"]==f and
                     t["io_cell"].endswith("/private_consumption/domestic_month_yen") and t["payer"]=="HH" and t["settlement"]=="cash") for f in F}
        total_hh=sum(val(t) for t in source if t["io_cell"].split("/")[0]=="Y" and
                     len(t["io_cell"].split("/"))>2 and t["io_cell"].split("/")[2]=="private_consumption")
        if b4.active:
            for r in price_rows:
                r["b4_premium"]=str(premium[r["industry"]])
        nominal.update(cpi=float(1+(sum(n*(prices[f]-1) for f,n in weights.items())+sum(val(t)*premium[t["supply_industry"]] for t in source if b4.retail(t)))/total_hh),
                       deflator=nominal["production_yen"]/totals[0] if totals[0] else None)
    if OPTIONS["tax"]:
        from integrated_accounts import accounts
        # The income tax follows all earned flows and never enters its own base.
        opening_ledger=Ledger(state)
        taxable,_=accounts(tx,classify(tx,state["financial"],state.get("credit_state")),
            opening_ledger,opening_ledger.close(),nominal,(*totals,sum(income.values())),stats,prices["F6"])
        by_sector={r["sector"]:r for r in taxable}
        for t in source:
            if t["item"] not in TAX_IDS:
                continue
            p=t["payer"]
            inc,base,tax=assess(by_sector[p])
            paid=emit(t,tax,65)
            unpaid=tax-paid
            if unpaid:
                tx.append(dict(t,tx_id=f"B{len(tx)+1:05}",amount_yen=unpaid,settlement="accrual",
                               reference_tx_id=t["tx_id"],phase=65))
            key="payable:"+t["tx_id"]
            old=stocks.get((key,"G",p),0)
            recovered=sum(val(r) for r in tx if r.get("arrears_instrument")==key)
            tax_rows.append(dict(sector=p,template_id=t["tx_id"],pretax_income_yen=inc,positive_base_yen=base,
                                 tax_assessed_yen=tax,tax_paid_yen=paid,new_tax_arrears_yen=unpaid,
                                 opening_tax_arrears_yen=old,tax_arrears_repaid_yen=recovered,
                                 closing_tax_arrears_yen=old-recovered+unpaid))
    if book:lc.settle(book,source,emit,wallet,cash,tx)
    if 'G' in dist.mode:hg.finish(credit,credit_bank,tx,source[0],cash,month)
    import recycle
    if recycle.rate:recycle.close(tx,wallet,cash,capital_rows,credit_decisions,source,month,state)
    if dist.mode:dist.close(source,stocks,tx,cash,wallet,capital_rows,emit,credit_decisions)
    assert pair is None
    audit_due(current_due,tx)
    return tx,batches,inventory,constraints,industry,stats,(*totals,sum(income.values())),snapshot,income,cash_limits,dict(shared_trace=shared_trace,desk_g=desk_g,book=book,tax_rows=tax_rows,government_funding=government_funding,procurement_estimate=procurement_estimate,credit_state=credit,credit_decisions=credit_decisions,credit_bank=credit_bank,debt_service=debt_service,capital_state=capital,capital_rows=capital_rows,capital_orders=orders,capital_templates=templates,labor_state=labor_state,labor_rows=labor_rows,labor_events=labor_events,labor_counts=labor_counts,price_rows=price_rows,
       nominal=nominal,next_prices=next_prices,household_rows=household_rows,planning=planning,demand_rows=demand_rows,effective=effective,restart_log=restart_log,wallet=wallet,financing=financing,obligations=obligations,replenishment=replenishment,fulfillment=fulfillment,allocation=allocation,procurement=procurement,propagation=propagation,
          funding_limits=[dict(open_term_yen=term_stock,term_limit_yen=term_stock//4,term_used_yen=term_used,
              open_bill_yen=funding.bills,bill_limit_yen=max(0,min(funding.initial_reserves//100,funding.equity//4)),
              bills_used_yen=funding.bills_used,opening_bank_equity_yen=funding.equity,closing_row_yen=cash['ROW'])])









def inventory_duty(paid,plan,tax):
    assert 0<=paid<=plan and plan>0 and tax>=0
    return tax*paid//plan

def audit_due(due,tx):
    actual=Counter()
    for r in tx:
        k=r.get('reference_tx_id')
        if k in due and r['settlement'] in ('cash','accrual'):
            actual[k]+=val(r)
    assert dict(actual)=={k:v for k,v in due.items() if v},(due,actual)


def simultaneous(outgoing,incoming,available,free,weights):
    # Same bilateral weights. Equal gross legs are always feasible.
    assert 0<=outgoing<=incoming and available>=0 and min(free.values())>=0
    debit=spread(outgoing,weights)
    for gross in range(min(incoming,outgoing+available),outgoing-1,-1):
        credit=spread(gross,weights)
        if all(debit[f]<=credit[f]+free[f] for f in weights):
            return gross,credit,debit
    raise AssertionError('matched legs')
