"""Only the purchaser of identified F2 residential construction is revised."""
from engine import val,spread
from sourcec import read
from fractions import Fraction as F

def housing():
    io=[r for r in read('linked_d.csv') if r['code'] in ('4111011','4111021')]
    assert len(io)==2 and all(r['sector']=='F2' and not int(r['imports']) for r in io)
    s={r['cell']:F(r['billion']) for r in read('refs_f.csv') if r['file']=='2024s15_jp.xlsx'}
    return round(F(sum(int(r['private']) for r in io)*10**9,127094745*12)*s['W14']/(s['W14']+s['W11']))

def split(rows):
    x={r['tx_id']:dict(r) for r in rows}
    old=['R00607','R00608']
    assert sum(val(x[k]) for k in old)==4759852
    new=spread(housing(),{k:val(x[k]) for k in old})
    for k,j in zip(old,['R00609','R00610']):
        t,u=x[k],x[j]
        assert t['io_cell']==u['io_cell'] and t['recipient']==u['recipient']
        assert t['payer']=='HH' and u['payer']=='NFC'
        u['amount_yen']=val(u)+val(t)-new[k]
        t['amount_yen']=new[k]
        assert val(u)>0
        for v in (t,u):v['source']='F-f IO 4111011/2 residential share, SNA s15 owner proxy'
    assert len(x)==len(rows) and sum(map(val,x.values()))==sum(map(val,rows))
    return list(x.values())
