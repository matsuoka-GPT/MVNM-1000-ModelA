"""A narrow boundary for an unsupported, unfunded committed bank payment."""
class UndefinedBankAction(Exception):
    def __init__(self, phase, reason, equity, credit_capacity):
        super().__init__(reason)
        self.phase = phase
        self.equity = equity
        self.credit_capacity = credit_capacity


def require_bank_payment(state, committed, phase, requested, available, credit_capacity=0):
    from engine import Ledger, roll
    if requested <= available:
        return
    ledger = Ledger(state)
    roll(ledger, committed)
    ledger.close()
    equity = -ledger.b["BANK", "equity:net_worth"]
    if equity <= 0:
        raise UndefinedBankAction(phase, "unfunded committed bank payment requires an unmodeled resolution",
                                  equity, credit_capacity)
