from fractions import Fraction
from decimal import Decimal
import re
asset='row_new_equity'
rate=Fraction(0)
report=[]
def parse(config):
    v=config.get('external_investment_recirculation_rate','0')
    if isinstance(v,bool) or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',str(v)): raise ValueError(v)
    r=Fraction(Decimal(str(v)))
    if not 0<=r<=1:raise ValueError(v)
    return r
def eligible(tx):
    rows=[r for r in tx if r['item']=='external_property_income_received'
          and r['payer']=='ROW' and r['recipient']=='NFC' and r['reference_tx_id']=='R01021'
          and (r['settlement']=='cash' or (r['settlement']=='arrears_payment'
               and r.get('arrears_instrument')=='payable:R01021' and r['category']=='financial'))]
    if len({r['settlement'] for r in rows})!=len(rows) or any(r['item']=='row_subscription' for r in tx):
        raise ValueError('duplicate')
    return max(0,sum(r['amount_yen'] for r in rows)-709576)
def limit(wish,cash,reserve,blocked):
    return 0 if blocked else min(wish,max(0,cash-reserve))
def close(tx,wallet,cash,capital,credit,source,month,state):
    base=eligible(tx)
    desired=int(base*rate)
    ref=next(t for t in source if t['tx_id']=='R01021')
    split=lambda n:wallet.parts(ref,n)[1]
    addr=split(desired)
    for f,c in capital.items():
        d=next(x for x in credit if x['industry']==f)
        work=max(c['operating_reserve_yen'],d['total_operating_payment_yen'])
        due=max(c['confirmed_payments_proxy_yen'],d['scheduled_debt_service_yen']+d['legacy_interest_yen'])
        equip=max(0,c['requested_budget_yen']-sum(t['amount_yen'] for t in tx if t.get('capital_order') and t['payer']=='NFC' and t['buying_industry']==f and t['settlement']=='cash'))
        free=wallet.usable(f)
        block=any(r["debtor"]=="NFC" and r["carry_yen"] for r in state["arrears"]) or wallet.short[f]>0 or any(t['payer']=='NFC' and t['settlement']=='accrual' and not t['item'].endswith('reinvested') for t in tx)
        n=limit(addr[f],free,work+due+equip,block)
        report.append(dict(month=month,industry=f,rate=str(rate),eligible=split(base)[f],wish=addr[f],available=free,working=work,scheduled=due,equipment=equip,blocked=block,executed=n,unfilled=addr[f]-n,reason='' if n==addr[f] else 'shortfall' if block else 'domestic reserve'))
        if n:
            t=dict(ref,tx_id=f'B{len(tx)+1:05}',reference_tx_id='Z-'+str(month)+'-'+f,item='row_subscription',category='financial',instrument=asset,payer='NFC',recipient='ROW',amount_yen=n,buying_industry=f,supply_industry='',phase=99,source='ROW primary issue',asset_liability_effect=asset)
            wallet.update(t,n)
            cash['NFC']-=n;cash['ROW']+=n
            tx.append(t)

def validate(a,m,r):
    if m>54 and a['tables']['monthly_macro'][0]['month']!=m-1:raise ValueError('month')
    expected=dict(month=m-1,rate=str(r)) if r and m>54 else None
    if a.get('recycle')!=expected:raise ValueError('config or duplicate')
