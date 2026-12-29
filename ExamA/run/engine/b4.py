"""Current domestic assessments only. One reference incidence quote per sector."""
from fractions import Fraction as Q
from pathlib import Path
import os,json,csv,hashlib
root=Path(__file__).resolve().parents[1]
cfg=json.loads((root/'b4.json').read_bytes())
name=os.getenv('MV_B4','off')
mode=cfg['modes'][name]
rows=list(csv.DictReader((root/'b4coeff.csv').open()))
assert cfg['pass'] in ('none','reference_retail') and mode in ('off','uniform','industry')
assert len(rows)==7 and {r['F'] for r in rows}==set('F'+str(i) for i in range(7))
factors={r['F']:Q(r['k']) if mode=='industry' else Q(cfg['uniform']) if mode=='uniform' and name!='unit' else Q(1) for r in rows}
assert min(factors.values())>=0
active=any(k!=1 for k in factors.values())
digest=hashlib.sha256(b''.join((root/p).read_bytes() for p in ['b4.json','b4coeff.csv','b4rules.csv','b4mix.csv','b4moves.csv','engine/b4.py'])+name.encode()).hexdigest()
def retail(t):
    return (t['payer']=='HH' and t['recipient']=='NFC' and t['settlement']=='cash'
            and t['io_cell'].endswith('/private_consumption/domestic_month_yen'))
def eligible(t):
    return t['item']=='domestic_vat' and t['settlement']=='cash' and t['recipient']=='G' and t['payer']!='G' and t['io_cell'].startswith('VA/')
def adjust(t,n):
    return round(n*factors[t['buying_industry']]) if eligible(t) else n
def quote(source,prices):
    base=dict.fromkeys(prices,0); delta=base.copy()
    if active and cfg['pass']=='reference_retail':
        for t in source:
            if retail(t):base[t['supply_industry']]+=int(t['amount_yen'])
            if eligible(t) and t['payer']=='NFC':
                f=t['buying_industry'];n=int(t['amount_yen'])
                delta[f]+=adjust(t,n)-n
    return {f:prices[f]*Q(delta[f],n) if n else Q(0) for f,n in base.items()}
