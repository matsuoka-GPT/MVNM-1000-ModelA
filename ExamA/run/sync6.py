"""Month-local receipt reconciliation. No additional money or claims."""
from collections import Counter
from copy import deepcopy
import json
enabled=False
reject26=set()
bids25={};actual25={}
class Retry(Exception):pass

def receipt(r,n):
    if not enabled or r['payer']!='HH' or r['recipient']=='HH' or r['settlement']!='cash':
        return n
    key=(r['reference_tx_id'],r['phase'],r['recipient'],r['item'])
    ordinal[key]+=1
    key=key+(ordinal[key],)
    received=max(0,n-hints.get(key,0))
    planned[r['tx_id']]=(key,n,received)
    return received

def finish(tx):
    if not enabled:return
    paid={t['tx_id']:t['amount_yen'] for t in tx if t['settlement']=='cash'}
    for t in tx:
        if t['item']=='major_repair' and t['settlement']=='cash':
            key=t['tx_id'][4:]
            paid[key]=paid.get(key,0)+t['amount_yen']
    actual={}
    for i,(k,n,expected) in planned.items():
        value=paid.get(i,0)
        assert 0<=value<=n,(i,k,n,value)
        if n>value:actual[k]=n-value
        if n>value or n>expected:events.append((i,k,n,expected,value))
    downstream.append([(t['tx_id'],t.get('reference_tx_id'),t['phase'],t['payer'],t['recipient'],t['item'],t['settlement'],t['amount_yen']) for t in tx if t['payer']!='HH' and t['settlement'] in ('cash','arrears_payment')])
    if bids25!=actual25:
        bids25.clear();bids25.update(actual25)
        raise Retry(actual)
    if any(e!=v for _,_,_,e,v in events):raise Retry(actual)

def resolve(advance,a,m,micro,out):
    global hints,planned,ordinal,events,downstream
    from simulate import TABLES
    snap=deepcopy((micro.A,micro.prior,micro.templates))
    reject26.clear();bids25.clear();actual25.clear()
    hints={};downstream=[];history=[]
    for step in range(16):
        actual25.clear()
        ordinal=Counter();planned={};events=[]
        try:
            b=advance(dict(a,state=deepcopy(a['state']),history2=deepcopy(a.get('history2',{}))),m)
        except Retry as exc:
            hints=exc.args[0];history.append(events)
            micro.A,micro.prior,micro.templates=deepcopy(snap)
            TABLES.clear()
            continue
        with (out/'sync.jsonl').open('a') as fp:
            json.dump(dict(m=m,passes=step+1,history=history,final=events,base=downstream[0] if step else [],last=downstream[-1] if step else []),fp)
            fp.write('\n')
        return b
    raise RuntimeError(('unresolved receipts',m,events[:4]))
