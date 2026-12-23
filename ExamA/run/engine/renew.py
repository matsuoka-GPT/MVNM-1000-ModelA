"""D2. One review at opening, preceding month's realized amortization only."""
import lifecycle as life
mode=0

def execute(request,approval,ticket,clean):
    return min(request,approval,ticket) if clean else 0

def review(book,f,m,gap,margin,clean,supply):
    rows=[g for g in book['groups'] if g['industry']==f and g['lender']=='BANK']
    ticket=change=0
    for g in rows:
        paid=g.get('principal_paid',0)
        valid=paid if clean and m>1 else 0
        ticket+=valid
        g.update(payment_vintage=m-1,prior_paid=paid,eligible=valid,used=0,expires=m)
    pool=[g for g in rows if not g['extension'] and g['opening'] and g['maturity']<m-1+120]
    request=sum(g['opening'] for g in pool) if mode==3 and gap else 0
    relief=sum(g['scheduled']-(g['opening']+119)//120 for g in pool)
    ok=request and clean and ticket and relief>0 and margin+relief>=0 and supply['bank_equity_yen']>0 and supply['liquidity_limit_yen']>0
    if ok:
        for g in pool:
            g.update(extension=m,anchor=m-1,anchor_paid=g['cumulative'],maturity=m-1+120,review='D2 renewed')
            new=life.due(g,m)
            change+=g['scheduled']-new
            g['scheduled']=new
        book['principal'][f]-=change
    return dict(ticket=ticket,clean=clean,forecast_before=gap,renew_request=request,renewed=request if ok else 0,
                old_margin=margin,review_margin=margin+relief,relief=change)

def consume(book,r,n):
    rows=[g for g in book['groups'] if g['industry']==r['industry'] and g['lender']=='BANK']
    available=remaining(rows,r.get('percent',100))
    amount=left=execute(r['refi_request'],n,available,r['clean'])
    for g in rows:
        use=min(left,g['eligible']-g['used'])
        g['used']+=use
        left-=use
    assert left==0
    r.update(refi_approved=amount,refi_draw=amount,ordinary_draw=n-amount)

# OFF preserves the D2/D3 interface and output schema.
policy=0

def tier(equity,assets):
    if equity<=0:return 'boundary'
    if equity*25>=assets:return 'normal'
    if equity*50>=assets:return 'partial'
    return 'stop'

common_floor19=False

def stage(s):
    e=s['bank_equity_yen']
    a=s.get('lending_base22',s['opening_bank_loans_yen'])
    band=tier(e,a)
    multiple={'normal':25,'partial':50}.get(band,0)
    if common_floor19 and band in ('normal','partial'):
        band,multiple='normal',50
    room=max(0,e*multiple-a-s['at_risk_principal_yen'])
    rate=(70 if policy==4 else 80) if band=='partial' else (100 if band=='normal' else 0)
    s.update(band=band,percent=rate,capital_limit_yen=room,credit_capacity_yen=min(room,s['liquidity_limit_yen']))

def buffer(policy,stress,rows,f):
    # Only current covered interest offsets the proxy. Arrears never offset it.
    covered=sum(g['interest'] for g in rows if g['industry']==f)
    return max(0,stress-covered) if policy in (2,3,4) else stress

def remaining(rows,percent):
    return max(0,sum(g['eligible'] for g in rows)*percent//100-sum(g['used'] for g in rows))

def restrict(supply,decisions,eligible):
    if supply['band']=='normal':return
    for r in decisions:
        k=r['industry'],r['purpose']
        cap=r.get('ticket',0)*supply['percent']//100
        eligible[k]=min(eligible[k],r.get('refi_limit',0),cap)
    supply['credit_capacity_yen']=min(supply['credit_capacity_yen'],sum(r.get('ticket',0)*supply['percent']//100 for r in decisions))

window=0
common=False

def refresh(credit,groups,m,rate):
    pool=credit.setdefault('vintages',[])
    assert credit.get('reviewed',0)<m
    credit['reviewed']=m
    credit['expired']=sum(v['left'] for v in pool if v['month']<m-window)
    pool[:]=[v for v in pool if v['month']>=m-window]
    if m==1:return
    for g in groups:
        if g['lender']=='BANK' and g['borrower']=='NFC' and not (g['missed_months'] or g.get('prior_due') or g.get('prior_interest')):
            add(pool,g['industry'],g['contract'],m-1,g['principal_paid'],rate)
    for x in credit['loans']:
        if x.get('paid_month')==m-1:
            add(pool,x['industry'],x['loan_id'],m-1,x['normal_paid'],rate)

def add(pool,f,tag,m,n,rate):
    if not n:return
    assert not any((v['month'],v['contract'])==(m,tag) for v in pool)
    cap=n*rate//100
    pool.append(dict(industry=f,contract=tag,month=m,paid=n,cap=cap,left=cap,used=0))

def balance(c,f):
    return sum(v['left'] for v in c['vintages'] if v['industry']==f)

def take(c,r,n):
    a=min(n,r.get('refi_request',0))
    left=a
    r['sources']=[]
    for v in c['vintages']:
        if v['industry']!=r['industry'] or not left or not v['left']:continue
        u=min(left,v['left'])
        v['left']-=u;v['used']+=u;left-=u
        r['sources'].append([v['contract'],v['month'],u])
    assert not left
    r.update(refi_approved=a,refi_draw=a,ordinary_draw=n-a)
