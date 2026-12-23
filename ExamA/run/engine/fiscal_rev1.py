"""Fixed fiscal assumptions for the 6e rev1 experiment."""
from fractions import Fraction
import json
from pathlib import Path

CONFIG_PATH=Path(__file__).with_name("fiscal_rev1.json")
CONFIG=json.loads(CONFIG_PATH.read_bytes())
TAX_IDS={"corporate_income_tax_nonfinancial","financial_corporation_income_tax"}
BENEFIT_IDS={"R01016","R01017"}
OPTIONS={"tax":True,"benefits":True}


def assess(account):
    income=account["gross_surplus_yen"]-account.get("cfc",0)+account.get("property_income",0)
    rate=Fraction(CONFIG["income_tax_rates"][account["sector"]])
    assert 0<=rate<=1
    base=max(0,income)
    return income,base,int(base*rate)


def extra_issue(requested,already_issued,monthly_limit,bank_cash):
    return max(0,min(requested,monthly_limit-already_issued,bank_cash//10))
