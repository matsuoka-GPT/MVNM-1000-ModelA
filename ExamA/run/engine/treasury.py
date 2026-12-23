"""Monthly envelope and two-period rolling peak. No accounting entries for forecasts."""
items={'government_consumption','import_government_consumption','domestic_input','import_intermediate','public_gfcf','import_public_gfcf'}
def measure(tx):
    incoming=[0]*4
    paid=[0]*4
    for r in tx:
        k=int(r['phase'])//10-1
        if not 0<=k<4 or r['settlement']!='cash' or r['payer']==r['recipient']:continue
        if r['recipient']=='G' and r['category']!='financial':incoming[k]+=int(r['amount_yen'])
        if r['payer']=='G' and r['item'] in items:paid[k]+=int(r['amount_yen'])
    return incoming,paid

def peak(cash,current,following,estimate):
    return max(0,current-cash,current+following-cash-estimate)

def plan(d,amount,previous,forecast):
    d.envelope=amount
    d.projection=[v//2 if forecast else 0 for v in previous]
    d.decisions=[]

def fund(d,k,emit,tx):
    assert k==len(d.decisions)
    inc,spent=measure(tx)
    budget=d.envelope
    remaining=max(0,budget-sum(spent))
    def quarter(j):return budget*(j+1)//4-budget*j//4 if j<4 else 0
    current=min(quarter(k),remaining)
    following=min(remaining-current,quarter(k+1))
    cash=d.cash['G']
    gap=peak(cash,current,following,d.projection[k])
    issued=d.issue(gap,'advance'+str(k+1),emit,10*(k+1))
    d.decisions.append(dict(q=k+1,prior_collected=sum(inc),prior_spent=sum(spent),remaining=remaining,
      budget=budget,planned=current,following=following,forecast=d.projection[k],deposit=cash,need=gap,
      issued=issued,unfunded=gap-issued,available=d.cash['G']))
    d.transactions=tx

def finish(d):
    incoming,paid=measure(d.transactions)
    for k,row in enumerate(d.decisions):
        row.update(actual=incoming[k],error=incoming[k]-row['forecast'],paid=paid[k],
                   end_remaining=max(0,row['remaining']-paid[k]),lapsed=max(0,row['planned']-paid[k]))
    return dict(incoming=incoming,decisions=d.decisions,unused=max(0,d.envelope-sum(paid)))

def extend(d,percent,term):
    log=[]
    before=sum(r['principal'] for r in d.rows)
    for r in list(d.rows):
        if r['holder']!='CB' or r['maturity']!=d.m or not r['principal']:continue
        n=r['principal']*percent//100
        assert 0<=n<=r['principal']
        new='roll-'+r['id']+'-'+str(d.m)
        log.append(dict(month=d.m,old=r['id'],new=new,eligible=r['principal'],rolled=n,maturity=d.m+term))
        if n:
            r['principal']-=n
            d.rows.append(dict(id=new,issuer='G',product='jgb',holder='CB',maturity=d.m+term,principal=n,source='CB extension'))
    assert before==sum(r['principal'] for r in d.rows)
    return log