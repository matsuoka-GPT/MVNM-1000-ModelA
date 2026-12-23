"""Equivalent integer largest remainders only in labor allocation."""
def install():
    import labor_policy
    original=labor_policy.spread
    def spread(amount,weights):
        if not amount or len(weights)<32 or type(amount)!=int or any(type(w)!=int for w in weights.values()):
            return original(amount,weights)
        den=sum(weights.values())
        assert den>0 and min(weights.values())>=0
        qr=[divmod(amount*w,den) for w in weights.values()]
        out=[q for q,r in qr]
        for i in sorted(range(len(out)),key=lambda i:-qr[i][1])[:amount-sum(out)]:
            out[i]+=1
        return dict(zip(weights,out))
    labor_policy.spread=spread
