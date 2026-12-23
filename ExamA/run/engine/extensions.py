from engine import *

def credit_limit(need,holding,eligible):
    return min(max(0,need),holding,eligible)

def obligation(item,unpaid):
    return unpaid if item=="external_property_income_received" else 0

def lot_need(use,opening,target=0,confirmed=0):
    return max(0,use+target-opening-confirmed)

def input_cap(planned,required,available):
    return min(planned,available*planned//required) if required else planned

class IndustryCash:
    def __init__(self,total):
        self.weights={r["industry"]:int(r["cash_deposits_yen"]) for r in ref("industry_initial_stocks")}
        self.open=spread(total,self.weights)
        self.balance=dict(self.open);self.low=dict(self.open)
        self.income=Counter();self.expense=Counter();self.short=Counter()
        self.credit_unused={"investment":Counter(),"working":Counter()}
        self.credit_spent={"investment":Counter(),"working":Counter()}
    def parts(self,t,n):
        a=t["buying_industry"];b=t["supply_industry"]
        pay=({a:n} if a else spread(n,self.weights)) if t["payer"]=="NFC" else {}
        get=({b:n} if b else spread(n,self.weights)) if t["recipient"]=="NFC" else {}
        return pay,get
    def purpose(self,t):
        if t.get("capital_order"):return "investment"
        if t.get("category")=="current" and t.get("io_cell","").startswith(("D/","M/","VA/")):return "working"
        return ""

    def usable(self,f,purpose=""):
        return self.balance[f]-sum(v[f] for k,v in self.credit_unused.items() if k!=purpose)

    def maximum(self,t,n):
        low,high=0,n
        while low<high:
            mid=(low+high+1)//2
            p,q=self.parts(t,mid)
            if all(v<=self.usable(f,self.purpose(t))+(q.get(f,0) if t["payer"]==t["recipient"] else 0) for f,v in p.items()):low=mid
            else:high=mid-1
        if low<n:
            p,_=self.parts(t,n-low);self.short.update(p)
        return low
    def update(self,t,n):
        p,q=self.parts(t,n)
        for f in F:
            self.balance[f]+=q.get(f,0)-p.get(f,0)
            self.low[f]=min(self.low[f],self.balance[f])
            assert self.low[f]>=0
        purpose=self.purpose(t)
        if purpose:
            for f,paid in p.items():
                gross=max(0,paid-q.get(f,0))
                used=min(gross,self.credit_unused[purpose][f])
                self.credit_unused[purpose][f]-=used
                self.credit_spent[purpose][f]+=used
        self.expense.update(p);self.income.update(q)

def wip_release(opening,additional_required,additional_available,completion_authorized):
    # No recognized completion without a lot-specific maturity and funded processing.
    if not completion_authorized or additional_available<additional_required:
        return opening,0
    return 0,opening+additional_required


