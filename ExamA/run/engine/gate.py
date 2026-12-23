import unittest,json
from engine import *
from finance import Funding,adjusted_interest

def state_open():
    s=json.loads((IN/"month2.json").read_text(encoding="utf8"))
    l=Ledger(s);closing=l.close()
    assert all(val(r,"closing_yen")==val(r) for r in closing)
    assert len(closing)==761 and len(l.claims)==346 and not l.rows
    assert sum(val(r,"closing_yen") for r in s["industry_liquidity"])==l.cash("NFC")
    assert sum(val(r,"closing_cost_yen") for r in s["inventory"])==next(val(r) for r in s["balance_sheet"] if r["sector"]=="NFC" and r["item"]=="inventory")
    return s

class FinanceTests(unittest.TestCase):
    def test_waterfall_limits(self):
        # income or deposits already available, term draw, monthly cumulative
        # cap, bill shortfall, buyer cap, zero equity, liquidity floor.
        for need,res,dep,expect in [(0,2000,0,0),(-5,2000,0,0),(10,2000,0,10),(100,2000,0,20),(100,10,200,0)]:
            f=Funding(80,100,2000,1000)
            self.assertEqual(f.bill_amount(need,res,dep),expect)
        f=Funding(80,3,2000,100)
        self.assertEqual([f.term_amount(0),f.term_amount(4),f.term_amount(30),f.term_amount(1)],[0,4,16,0])
        self.assertEqual([f.bill_amount(10,2000,0),f.bill_amount(8,2000,0)],[3,0])
        self.assertEqual(Funding(0,30,2000,0).bill_amount(10,2000,0),0)
        self.assertEqual(adjusted_interest(10,100,70),7)
    def test_bill_ledger(self):
        l=Ledger(state_open())
        item=dict(tx_id="test",settlement="bill_sale",amount_yen=15,payer="ROW",recipient="BANK",instrument="",
                  category="financial",io_cell="",gdp_component="",item="secondary_treasury_bill_sale")
        depot=l.cash("ROW");reserve=l.cash("BANK")
        before=sum(v for (p,k),v in l.b.items() if p=="G" and k.startswith("liability:treasury_bills"))
        l.apply(item)
        self.assertEqual(l.cash("ROW"),depot+15)
        self.assertEqual(l.cash("BANK"),reserve)
        self.assertEqual(sum(v for (p,k),v in l.b.items() if p=="G" and k.startswith("liability:treasury_bills")),before)
        l.close()
    def test_accrual_then_payment(self):
        l=Ledger(state_open())
        t=dict(tx_id="U",reference_tx_id="T1",settlement="accrual",amount_yen=35,payer="ROW",recipient="NFC",
               instrument="",category="current",io_cell="",gdp_component="",item="external_property_income_received")
        prior=l.cash("ROW");l.apply(t)
        s={"balance_sheet":[dict(r,amount_yen=r["closing_yen"]) for r in l.close()],"financial":l.claims}
        l2=Ledger(s)
        eq=l2.b["NFC","equity:net_worth"]
        l2.apply(dict(t,tx_id="P",settlement="arrears_payment",arrears_instrument="payable:T1",amount_yen=17,category="financial"))
        self.assertEqual(l2.cash("ROW"),prior-17)
        self.assertEqual(l2.b["NFC","financial_asset:payable:T1 / ROW"],18)
        self.assertEqual(l2.b["NFC","equity:net_worth"],eq)
        l2.close()
if __name__=="__main__":unittest.main()

