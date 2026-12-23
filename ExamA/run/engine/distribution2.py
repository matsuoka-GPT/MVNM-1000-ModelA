"""Optional decisions. The driver supplies only settled history."""
from fractions import Fraction
from engine import val, spread

mode=''
history={}
log=[]
COMP=('wage','employer_actual_gov','employer_actual_pension')
def capacity(avg,stock,available):
    wish=max(0,round(avg*Fraction(12763444,12763444+24363147)))
    return wish,min(wish,max(stock,0),max(available,0))

def term(stock,used,gap):
    return min(max(0,gap),max(0,stock//12-used))

def draw(t,n,cash,stocks,tx):
    p=t['payer']
    if p not in ('NPISH','OFI') or t['settlement']!='cash':return
    stock=stocks.get(('bank_time_deposit',p,'BANK'),0)
    used=sum(val(x) for x in tx if x['settlement']=='conversion' and x['payer']==p)
    gap=max(0,n-cash[p])
    v=term(stock,used,gap)
    if gap:log.append(dict(kind='term',payer=p,stock=stock,used=used,gap=gap,draw=v,before=cash[p],after=cash[p]+v))
    if v:
        tx.append(dict(t,tx_id=f'B{len(tx)+1:05}',item='time_deposit_redemption',recipient='BANK',
            amount_yen=v,category='financial',settlement='conversion',phase=61,data_class='C',
            reference_tx_id=t['tx_id'],io_cell='',supply_industry='',buying_industry='',gdp_component='',instrument=''))
        cash[p]+=v

def debts(t,stocks,tx):
    key='payable:'+t['tx_id']
    old=stocks.get((key,t['recipient'],t['payer']),0)
    new=sum(val(x) for x in tx if x['settlement']=='accrual' and x['reference_tx_id']==t['tx_id'])
    paid=sum(val(x) for x in tx if x.get('arrears_instrument')==key and x['settlement']=='arrears_payment')
    assert old+new>=paid
    return old,new,paid

def close(source,stocks,tx,cash,wallet,capital,emit,credit):
    if 'S' in mode:
        queue=[]
        for t in source:
            if t['item'] not in COMP or t['settlement']!='cash':continue
            old,new,paid=debts(t,stocks,tx)
            if old+new>paid:queue.append((old<=paid,COMP.index(t['item']),t,old,new,paid))
        for _,__,t,old,new,paid in sorted(queue,key=lambda x:x[:2]):
            p=t['payer'];before=cash[p];due=old+new-paid
            x=dict(t,settlement='arrears_payment',category='financial',arrears_instrument='payable:'+t['tx_id'])
            v=emit(x,due,66)
            assert 0<=v<=min(before,due)
            log.append(dict(kind='retry',payer=p,recipient=t['recipient'],ref=t['tx_id'],old=old,new=new,prior_paid=paid,before=before,retry=v,left=due-v))
    if 'D' not in mode:return
    t=next(t for t in source if t['item']=='corporate_dividends')
    blocked=any(a+b>c for x in source if x['payer']=='NFC' and x['settlement']=='cash'
                and (x['item'] in COMP or 'income_tax' in x['item']) for a,b,c in [debts(x,stocks,tx)])
    h=history['profits']
    avg=Fraction(sum(h),len(h)) if h else Fraction()
    w=history['weights']
    wish,cap=capacity(avg,history['saved'],0 if blocked else cash['NFC'])
    shares=spread(cap,w) if sum(w.values()) else dict.fromkeys(w,0)
    for f,target in shares.items():
        r=capital[f]
        loan=next(x for x in credit if x['industry']==f)
        acquired=sum(val(x) for x in tx if x.get('capital_order') and x['payer']=='NFC' and x['buying_industry']==f and x['settlement']=='cash')
        reserve=max(r['operating_reserve_yen'],loan['total_operating_payment_yen'])+loan['scheduled_debt_service_yen']+loan['legacy_interest_yen']+max(0,r['requested_budget_yen']-acquired)
        free=max(0,wallet.usable(f)-reserve)
        v=emit(dict(t,buying_industry=f),min(target,free),67)
        assert v==min(target,free)
        log.append(dict(kind='dividend',industry=f,avg=float(avg),stock=history['saved'],wish_sector=wish,
                        blocked=blocked,weight=w[f],target=target,reserve=reserve,free=free,paid=v))
