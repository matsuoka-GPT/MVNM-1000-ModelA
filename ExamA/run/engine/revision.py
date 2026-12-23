from collections import Counter
from fractions import Fraction

def buyer_rates(charges, available):
    """Reserve gross charges by actual settlement account across all requests."""
    totals = Counter()
    for accounts in charges.values():
        totals.update(accounts)
    limits = {account: min(Fraction(1), Fraction(max(0, available[account]), total))
              for account, total in totals.items() if total > 0}
    return {buyer: min((limits[a] for a, cost in accounts.items() if cost > 0),
                       default=Fraction(1)) for buyer, accounts in charges.items()}

def funding_due(payer, settlement, phase, timely):
    return payer == "ROW" and (phase == 63 or
                               (timely and settlement in ("cash", "arrears_payment")))
