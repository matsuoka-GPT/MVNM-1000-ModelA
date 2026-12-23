"""Reference-plan allocation only. Preserve each input supplier's total."""
import csv,os
from collections import defaultdict,Counter
from functools import lru_cache
from pathlib import Path

@lru_cache(None)
def data():
    with (Path(__file__).resolve().parents[1]/'w_io.csv').open(encoding='utf-8-sig') as h:
        return list(csv.DictReader(h))

def split(rows,stage):
    parts=defaultdict(Counter)
    for r in data():
        if r['kind']=='product' and r['boundary']!='government':
            parts[r['supplier']][r['group']]+=int(r['national_million'])
    pairs=defaultdict(dict)
    ids={t['tx_id']:t for t in rows}
    for t in rows:
        if t['buying_industry']=='F3' and t['payer'] in ('NFC','HH') and t['item'] in ('domestic_input','import_intermediate','import_tax_intermediate'):
            pairs[t['io_cell'],t['recipient']][t['payer']]=t
    def owner(t,n,kind):
        if n:rows.append(dict(t,tx_id=t['tx_id']+'H',amount_yen=str(n),owner_cost=kind,source='IO 553101 '+kind))
    for pair in pairs.values():
        if len(pair)!=2:continue
        h,n=pair['HH'],pair['NFC']
        w=parts[h['supply_industry']]
        total=int(h['amount_yen'])+int(n['amount_yen'])
        den=sum(w.values())
        home=(total*w['home']+den//2)//den
        market=(total-home+6)//13
        h['amount_yen']=str(market);n['amount_yen']=str(total-home-market)
        owner(h,home,'maintenance')
    if stage==2:
        vat,tax=ids['R00899'],ids['R00900']
        base=int(vat['amount_yen'])+int(tax['amount_yen'])
        levy=next(int(r['national_million']) for r in data() if r['group']=='home' and r['code']=='9411000')
        home=round(levy*10**9/(127094745*12))
        assert 0<home<base
        new=((base-home)*int(vat['amount_yen'])+base//2)//base
        vat['amount_yen']=str(new);tax['amount_yen']=str(base-home-new)
        owner(tax,home,'levy')
    return rows
