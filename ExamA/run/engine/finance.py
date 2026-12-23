"""C-design limits agreed before continuous execution."""
from dataclasses import dataclass

@dataclass
class Funding:
    term: int
    bills: int
    initial_reserves: int
    equity: int
    term_used: int=0
    bills_used: int=0

    def term_amount(self, need):
        amount=min(max(need,0),self.term//4-self.term_used)
        self.term_used+=amount
        return amount

    def bill_amount(self, need, reserves, deposits):
        # Gross same-bank purchase does not debit reserves; liquidity coverage
        # constrains the resulting increase in demand-deposit liabilities.
        liquidity=max(0,reserves*20-deposits)
        limit=max(0,min(self.initial_reserves//100,self.equity//4)-self.bills_used)
        amount=min(max(need,0),max(0,self.bills-self.bills_used),liquidity,limit)
        self.bills_used+=amount
        return amount

def adjusted_interest(initial_payment,initial_holding,current_holding):
    return initial_payment*current_holding//initial_holding if initial_holding else 0

