"""Optional same-bank secondary purchases. The object is local to one month."""
enabled=False
trace=[]
JGB=('jgb','ROW','G')
def eligible(key):
    return key==JGB

class Secondary:
    def __init__(self,stocks,templates):
        self.balance=stocks.get(JGB,0)
        self.used=0
        self.bid=enabled and stocks.get(('jgb','BANK','G'),0)>0 and any(
            x['item']=='government_interest' and x['recipient']=='BANK' and
            int(x['amount_yen'])>0 for x in templates)
    def buy(self,need,funding,reserves,deposits):
        cap=min(funding.initial_reserves//100,funding.equity//4)
        remaining=cap-funding.bills_used-self.used
        cover=reserves*20-deposits
        n=max(0,min(need,self.balance-self.used,remaining,cover)) if self.bid else 0
        self.used+=n
        return n

exclude_equity=False
manage=0
report={}
previous=0

def budget(opening,unpaid,scheduled):
    global report
    report=dict(opening=opening,old_due=unpaid,scheduled=scheduled,
        gross_need=unpaid+scheduled,opening_gap=max(0,unpaid+scheduled-opening))

def invest(cash,forecast,net,blocked,room):
    if blocked:return 0
    return max(0,min(cash-forecast,net,room))

def close_month(cash,tx,term,limit,equity,template):
    actual=sum(r['request'] for r in trace if r['mode']=='cash')
    miss=sum(r['miss'] for r in trace)
    sold=sum(r['term']+r['bills']+r['jgb'] for r in trace)
    unpaid=sum(int(r['amount_yen']) for r in tx if r['payer']=='ROW' and r['settlement']=='accrual' and not (exclude_equity and r['item']=='external_property_income_reinvested'))+sum(r['miss'] for r in trace if r['mode']=='arrears_payment')
    forecast=max(report['scheduled'],actual,previous)+unpaid
    net=cash['ROW']-report['opening']-sold
    room=limit-term
    candidate=invest(cash['ROW'],forecast,net,miss or sold or unpaid or equity<=0,room)
    n=candidate if manage==3 else 0
    report.update(current=actual,prior=previous,forecast=forecast,net=net,pre=cash['ROW'],unpaid=unpaid,room=room,candidate=candidate,placement=n)
    if n:
        cash['ROW']-=n
        assert cash['ROW']>=forecast
        tx.append(dict(template,tx_id=f"B{len(tx)+1:05}",item="row_term_placement",payer="ROW",recipient="BANK",amount_yen=n,category="financial",settlement="placement",phase=64,data_class="C",reference_tx_id=template["tx_id"],io_cell="",supply_industry="",buying_industry="",gdp_component="",instrument=""))

noncash=False
def d43(t):
    if not noncash:return 0
    # i2 W29, W13 in 0.1 billion JPY
    from fractions import Fraction
    return round(Fraction({'R01021':43999,'R01022':8643}.get(t['tx_id'],0)*10**11,127094745*12))
