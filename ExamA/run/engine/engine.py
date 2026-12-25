"""Eight-sector yen ledger. Posting invariant extracted from legacy run.py."""
from common import *
import json

REF="step6b1_rev1_"
def ref(name):
    rows=readfile(IN/(REF+name+".csv"))
    if name=="monthly_transaction_plan" and __import__("os").getenv("MV_F3")=="1":
        byid={t["tx_id"]:t for t in rows}
        for i in range(876,880):
            n,h=[byid[f"R{j:05}"] for j in (i,i+4)]
            assert n["item"]==h["item"] and h["buying_industry"]=="F3"
            amount=int(n["amount_yen"])+int(h["amount_yen"])
            hh=(amount+6)//13
            n["amount_yen"],h["amount_yen"]=str(amount-hh),str(hh)
    if name=="monthly_transaction_plan" and int(__import__('os').getenv('MV_HOME','0')):
        from owner_w import split
        return split(rows,int(__import__('os').environ['MV_HOME']))
    return rows
def readfile(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def save2(name,rows,fields=None):
    with (OUT/f"step6b2{name}.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fields or list(rows[0]));w.writeheader();w.writerows(rows)
def val(r,k="amount_yen"):return int(r[k])
def spread(amount,weights):
    if not amount:return dict.fromkeys(weights,0)
    return dict(zip(weights,apportion(amount,list(weights.values()))))
def quarter(n,k):return n*(k+1)//4-n*k//4

class Ledger:
    def __init__(self,state=None):
        self.b=Counter();self.rows=[];self.minima={}
        self.opening=[dict(r) for r in state["balance_sheet"]] if state else ref("opening_balance_sheet")
        self.claims=[dict(r) for r in state["financial"]] if state else ref("financial_counterpart_matrix")
        self.keys={(r["sector"],r["side"]+":"+r["item"]) for r in self.opening}
        self.liquid={r["sector"]:("cb_reserves / CB" if r["sector"]=="BANK" else
                        "government_deposit / CB" if r["sector"]=="G" else "bank_transaction_deposit / BANK")
                     for r in self.opening if r["sector"]!="CB"}
        self.rails={p:("financial_asset:"+key) for p,key in self.liquid.items()}
        entries=[(r["sector"],r["account"],val(r,"debit_yen")-val(r,"credit_yen")) for r in ref("opening_journal_plan")]
        if state:
            self.b.update({(r["sector"],r["side"]+":"+r["item"]):val(r)*(-1 if r["side"] in ("liability","equity") else 1) for r in self.opening})
        else:self.post("opening", entries)
        assert all(self.b[r["sector"],r["side"]+":"+r["item"]]==val(r)*(-1 if r["side"] in ("liability","equity") else 1) for r in self.opening)
        self.minima={p:self.cash(p) for p in self.rails}
    def post(self,tx,entries):
        sums=Counter()
        for party,k,v in entries:
            assert (party,k) in self.keys
            sums[party]+=v
        if any(sums.values()):raise ValueError((tx,sums))
        for p,k,v in entries:
            self.b[p,k]+=v
            if v:self.rows.append(dict(tx_id=tx,sector=p,account=k,debit_yen=max(0,v),credit_yen=max(0,-v)))
    def cash(self,p):
        return self.b[p,self.rails[p]] if p in self.rails else None
    def cash_legs(self,t):
        a,b=t["payer"],t["recipient"];n=val(t)
        result=Counter()
        if a==b:return result
        def rail(p):
            if p=="CB":return None
            label=self.liquid[p];i,j=label.split(" / ")
            return i,p,j
        ar,br=rail(a),rail(b)
        if ar:result[ar]-=n
        if br:result[br]+=n
        ap=ar[-1] if ar else "CB";bp=br[-1] if br else "CB"
        if ap!=bp:result["cb_reserves","BANK","CB"]+=n if ap=="CB" else -n
        if t["instrument"]:result[t["instrument"],a,b]+=n
        return result
    def ensure_credit_pair(self,instrument,borrower="NFC"):
        if any((r["instrument_id"],r["holder"],r["issuer"])==(instrument,"BANK",borrower) for r in self.claims):
            return
        for party,side,peer in (("BANK","financial_asset",borrower),(borrower,"liability","BANK")):
            item=instrument+" / "+peer
            self.keys.add((party,side+":"+item))
            self.opening.append(dict(sector=party,side=side,item=item,amount_yen="0",reference_date="2015-12-31"))
        self.claims.append(dict(self.claims[0],instrument_id=instrument,holder="BANK",issuer=borrower,opening_yen="0",
                                source="6d-5 domestic credit",measurement="C"))

    def register26(self,item,h,i):
        if (h,'financial_asset:'+item+' / '+i) in self.keys:return
        for party,side,other in ((h,'financial_asset',i),(i,'liability',h)):
            label=item+' / '+other
            self.keys.add((party,side+':'+label))
            self.opening.append(dict(sector=party,side=side,item=label,amount_yen='0',reference_date='2015-12-31'))
        self.claims.append(dict(self.claims[0],instrument_id=item,holder=h,issuer=i,opening_yen='0',
                                source='F2 contract settlement',measurement='C',validation='paired'))

    def apply(self,t):
        tx=t["tx_id"];n=val(t)
        legs=self.cash_legs(t) if t["settlement"]=="cash" else Counter()
        if t["instrument"]=="row_new_equity" and ("NFC","financial_asset:row_new_equity / ROW") not in self.keys:
            for party,side,peer in (("NFC","financial_asset","ROW"),("ROW","liability","NFC")):
                item="row_new_equity / "+peer
                self.keys.add((party,side+":"+item))
                self.opening.append(dict(sector=party,side=side,item=item,amount_yen="0",reference_date="post53"))
            self.claims.append(dict(instrument_id="row_new_equity",holder="NFC",issuer="ROW",opening_yen="0",reference_date="post53",source="primary issue",measurement="C",validation="paired"))
        if t.get('instrument')=='construction_advance':
            self.register26('construction_advance','HH','NFC')
        mode=t["settlement"]
        if mode.startswith("credit_"):
            borrower=t["recipient"] if mode=="credit_draw" else t["payer"]
            from credit_policy import PRINCIPAL, INTEREST, DEPOSIT
            if mode!="credit_interest_accrued":
                legs[DEPOSIT,borrower,"BANK"]=n if mode=="credit_draw" else -n
            if mode in ("credit_draw","credit_principal"):
                self.ensure_credit_pair(PRINCIPAL,borrower)
                legs[PRINCIPAL,"BANK",borrower]=n if mode=="credit_draw" else -n
            elif mode in ("credit_interest_accrued","credit_interest_recovery"):
                self.ensure_credit_pair(INTEREST,borrower)
                legs[INTEREST,"BANK",borrower]=n if mode=="credit_interest_accrued" else -n
        if mode=="placement":
            assert n>0 and t['payer']=='ROW' and t['recipient']=='BANK'
            legs["bank_time_deposit","ROW","BANK"]=n
            legs["bank_transaction_deposit","ROW","BANK"]=-n
        if t["settlement"]=="conversion":
            legs["bank_time_deposit",t["payer"],"BANK"]=-n
            legs["bank_transaction_deposit",t["payer"],"BANK"]=n
        if t["settlement"]=="jgb_sale":
            assert t["payer"]=="ROW" and t["recipient"]=="BANK" and n>0
            assert n<=self.b["ROW","financial_asset:jgb / G"]
            legs["jgb","ROW","G"]=-n
            legs["jgb","BANK","G"]=n
            legs["bank_transaction_deposit","ROW","BANK"]=n
        if t["settlement"]=="bill_sale":
            legs["treasury_bills","ROW","G"]=-n
            legs["treasury_bills","BANK","G"]=n
            legs["bank_transaction_deposit","ROW","BANK"]=n
        if t["settlement"]=="arrears_payment":
            legs=self.cash_legs(t)
            legs[t["arrears_instrument"],t["recipient"],t["payer"]]-=n
        if t["settlement"]=="accrual":
            key=(t.get("arrears_instrument","payable:"+t["reference_tx_id"]),t["recipient"],t["payer"])
            legs[key]=n
            item,h,i=key
            for party,side,other in ((h,"financial_asset",i),(i,"liability",h)):
                ident=(party,side+":"+item+" / "+other)
                if ident not in self.keys:
                    self.keys.add(ident)
                    self.opening.append(dict(sector=party,side=side,item=item+" / "+other,amount_yen="0",reference_date="2015-12-31"))
            if not any(r["instrument_id"]==item for r in self.claims):
                self.claims.append(dict(self.claims[0],instrument_id=item,holder=h,issuer=i,opening_yen="0",
                                        source="D43 equity" if item.startswith("direct_equity_increment:") else "contractual unpaid property income; rev1 carry",measurement="C"))
            if item in ('construction_due','construction_refund'):
                for line in self.claims:
                    if line['instrument_id']==item:
                        line.update(validation='paired',source='F2 work or contract refund',measurement='C')
            if item.startswith("direct_equity_increment:"):
                for line in self.claims:
                    if line['instrument_id']==item:
                        line.update(validation="paired",reference_date="post-53 flow")
        if t.get('offset26'):
            u=t['offset26']
            assert 0<u<=n
            legs['construction_due','NFC','HH']-=u
            legs['construction_advance','HH','NFC']-=u
        if t.get('reclass26'):
            self.register26('construction_refund','HH','NFC')
            legs['construction_advance','HH','NFC']-=n
            legs['construction_refund','HH','NFC']+=n
        if t.get('waive26'):
            legs['construction_refund','HH','NFC']-=n
            legs['construction_due','NFC','HH']-=n
        entries=[]
        for (instrument,h,i),a in legs.items():
            entries.extend(((h,"financial_asset:"+instrument+" / "+i,a),(i,"liability:"+instrument+" / "+h,-a)))
        if t["settlement"] in ("cash","accrual","credit_interest_cash","credit_interest_accrued") and not t["instrument"]:
            entries.extend(((t["payer"],"equity:net_worth",n),(t["recipient"],"equity:net_worth",-n)))
        changes=nonfinancial(t,self.opening)
        for (p,k),amount in changes.items():
            entries.extend(((p,"nonfinancial_asset:"+k,amount),(p,"equity:net_worth",-amount)))
        if t.get('paired_yen'):
            # Retain gross journals; check liquidity only at the atomic batch boundary.
            if t['reference_tx_id']=='R01021':
                assert not getattr(self,'pending_pair',None) and n>=t['paired_yen']
                self.pending_pair=tx,entries,t['paired_yen']
                return legs
            first,rows,amount=self.pending_pair
            assert t['reference_tx_id']=='R01022' and n==amount==t['paired_yen']
            self.post(first,rows)
            self.pending_pair=None
        assert not getattr(self,'pending_pair',None)
        self.post(tx,entries)
        for p in self.rails:
            self.minima[p]=min(self.minima[p],self.cash(p))
            assert self.cash(p)>=0,(tx,p,self.cash(p))
        return legs
    def close(self):
        result=[]
        for r in self.opening:
            p,k,item=r["sector"],r["side"],r["item"]
            amount=self.b[p,k+":"+item]*(-1 if k in ("liability","equity") else 1)
            assert amount>=0 or k=="equity",(p,k,item,amount)
            result.append(dict(r,closing_yen=amount,transaction_change_yen=amount-val(r)))
        if hasattr(self,'retired23'):
            for r in result:
                if r['sector']=='HH' and (r['item']=='housing' or r['side']=='equity'):
                    r['other_volume_yen']=-self.retired23
                    r['flow_ex_volume_yen']=r['transaction_change_yen']+self.retired23
        for r in self.claims:
            if r["issuer"]:
                k,h,i=r["instrument_id"],r["holder"],r["issuer"]
                assert self.b[h,"financial_asset:"+k+" / "+i]+self.b[i,"liability:"+k+" / "+h]==0
        for p in S:
            assert sum(v for (owner,k),v in self.b.items() if owner==p)==0
        return result

def nonfinancial(t,opening):
    p=t["payer"];n=val(t);item=t["item"]
    if item=="inventory_change" or item=="actual_inventory_cost_change":
        return {(p,"inventory"):n}
    if t["gdp_component"]=="cfc":
        names=("housing","buildings_structures","equipment","defence","biological_resources","intellectual_property")
        weights={r["item"]:val(r) for r in opening if r["sector"]==p and r["side"]=="nonfinancial_asset" and r["item"] in names}
        return {(p,k):-v for k,v in spread(n,weights).items()}
    if t["category"]=="capital" and t["io_cell"] and item not in ("inventory_border_purchase","inventory_import_tax") and not item.startswith("capital_transfer"):
        asset="housing" if item=="housing_investment" else "buildings_structures" if t["supply_industry"]=="F2" else "equipment"
        return {(p,asset):n}
    return {}

def roll(ledger,tx):
    matrix=defaultdict(Counter);summary=[];cfc=defaultdict(list)
    for t in tx:
        if t["gdp_component"]=="cfc":
            cfc[t["payer"]].append(t)
            legs={}
        else:
            legs=ledger.apply(t)
        for (item,h,i),d in legs.items():
            x=matrix["financial",item];x[h]-=d;x[i]+=d
        if t["settlement"] in ("cash","accrual","credit_interest_cash","credit_interest_accrued") and t["category"]!="financial":
            x=matrix[t["category"],t["item"]];x[t["payer"]]-=val(t);x[t["recipient"]]+=val(t)
        summary.append(dict(**t,posted_cash_yen=val(t) if t["settlement"] in ("cash","credit_draw","credit_principal","credit_interest_cash","credit_interest_recovery") else 0))
    assert not getattr(ledger,'pending_pair',None)
    for party,items in cfc.items():
        ledger.apply(dict(items[0],tx_id="CFC/"+party,amount_yen=sum(val(r) for r in items)))
    tfm=[dict(category=c,item=k,**{p:x[p] for p in S},row_residual_yen=sum(x.values())) for (c,k),x in sorted(matrix.items())]
    assert all(r["row_residual_yen"]==0 for r in tfm)
    assert all(sum(r[p] for r in tfm)==0 for p in S)
    return tfm,summary





