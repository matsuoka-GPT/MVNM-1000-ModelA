"""Contract cash reconstruction and a distinct SNA classification of realized interest."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json

from engine import ROOT, S, spread, val

FIN = ("BANK", "CB", "OFI")
INTEREST = {
    "R01025": ("NFC", True),
    "R01026": ("HH", True),
    "R01027": ("HH", False),
    "R01028": ("NFC", False),
}
LOAN = {"loans": Fraction("0.01"), "other_bonds": Fraction("0.005")}
DEPOSIT = {"bank_transaction_deposit": Fraction("0.0002"), "bank_time_deposit": Fraction("0.001")}
MODE = None
managed = False


def configure(name):
    global MODE
    MODE = None if name is None else json.loads((ROOT / (name + ".json")).read_bytes())
    from labor_policy import setup
    setup.cache_clear()
    from credit_policy import reference
    reference.cache_clear()
    return None if name is None else sha256((ROOT / (name + ".json")).read_bytes()).hexdigest()


def annual():
    if not MODE or 'bank_loan_annual_rate' not in MODE:return None
    value=MODE['bank_loan_annual_rate']
    if not isinstance(value,str) or not 0<Fraction(value)<1:
        raise ValueError('use annual decimal string, e.g. 0.02')
    return Fraction(value)

def rebuild(source, claims, original=False):
    allocate=managed and not original
    if MODE is None:
        return source, []
    output, audit = [], []
    credit_activity = Counter()
    accounts = Counter()
    if allocate:
        for r in claims:
            if r["holder"] not in ("HH","NFC"):continue
            if (r["issuer"]=="BANK" and r["instrument_id"] in DEPOSIT) or (r["issuer"]=="OFI" and r["instrument_id"]=="insurance_pension"):
                accounts[r["issuer"]]+=val(r,"opening_yen")
        assert min(accounts["BANK"],accounts["OFI"])>0
    for claim in claims:
        if claim["instrument_id"] == "loans" and claim["issuer"] in ("NFC", "HH") and claim["holder"] in ("BANK", "OFI"):
            credit_activity[claim["holder"]] += val(claim, "opening_yen")
    # The F6 product is mixed. The credit-servicing segment alone uses this proxy.
    # Other service families, staff, taxes and fixed capital retain existing ownership.
    for t in source:
        parent = t["tx_id"]
        fee = (t["item"] == "domestic_input" and t["supply_industry"] == "F6"
               and t["recipient"] == "BANK" and t["payer"] in ("HH", "NFC") and t["settlement"] == "cash")
        cost = (t["buying_industry"] == "F6" and t["payer"] == "BANK"
                and (t["io_cell"].startswith(("D/", "M/")) or t["item"] in (
                     "wage", "employer_actual_gov", "employer_actual_pension", "employer_imputed",
                     "other_production_tax", "domestic_vat")))
        subsidy = t["buying_industry"] == "F6" and t["recipient"] == "BANK" and t["item"] == "production_subsidy"
        if fee or cost or subsidy:
            amount = val(t)
            activity_share = Fraction(MODE["servicing_share"])
            servicing = spread(round(amount * activity_share), credit_activity)
            parts = dict(BANK=amount - servicing["OFI"], OFI=servicing["OFI"])
            # Intra-bank memo entries have no independent external counterparty.
            if allocate and not (t['settlement']=='memo' and t['payer']==t['recipient']):
                other=spread(amount-sum(servicing.values()), accounts)
                parts={k:servicing[k]+other[k] for k in ("BANK","OFI")}
                assert sum(parts.values())==amount
            role = "payer" if cost else "recipient"
            for institution, value in parts.items():
                if value:
                    child = parent + "-" + institution
                    output.append(dict(t, tx_id=child, amount_yen=value, parent_tx_id=parent, **{role: institution}))
                    audit.append(dict(action="REPLACE", parent=parent, child=child,
                                      product="f6_" + ("associated_cost" if cost else "subsidy" if subsidy else "cash_fee"),
                                      payer=output[-1]["payer"], recipient=output[-1]["recipient"], amount_yen=value, stock_yen=None))
            assert sum(parts.values()) == amount
            continue
        if parent not in INTEREST:
            output.append(t)
            continue
        party, paid = INTEREST[parent]
        rates = LOAN if paid else DEPOSIT
        weights = {}
        amounts = {}
        for row in claims:
            product, holder, issuer = (row[k] for k in ("instrument_id", "holder", "issuer"))
            if product not in rates or int(row["opening_yen"]) <= 0:
                continue
            eligible = issuer == party and holder in ("BANK", "OFI") if paid else holder == party and issuer == "BANK"
            if eligible:
                key = product, holder, issuer
                weight = MODE["bank_loan_weight"] if product == "loans" and holder == "BANK" else 100
                weights[key] = int(row["opening_yen"]) * rates[product] * weight
                amounts[key] = val(row, "opening_yen")
        if not weights:
            raise ValueError(f"No matched principal for {parent}")
        supported = min(val(t), round(sum(weights.values()) / 1200))
        for number, (key, paid_yen) in enumerate(spread(supported, weights).items(), 1):
            if annual() is not None and key==('loans','BANK',party):
                direct=round(amounts[key]*annual()/12)
                supported+=direct-paid_yen
                paid_yen=direct
            elif not paid_yen:
                continue
            product, holder, issuer = key
            child = f"{parent}-I{number}"
            output.append(dict(t, tx_id=child, payer=issuer, recipient=holder, amount_yen=paid_yen,
                               item=product + "_legacy_interest", financial_product=product,
                               parent_tx_id=parent, source=t["source"] + "; rev2 modeled product and counterparty"))
            audit.append(dict(action="REPLACE", parent=parent, child=child, product=product,
                              payer=issuer, recipient=holder, amount_yen=paid_yen, stock_yen=amounts[key]))
        assert sum(row["amount_yen"] for row in audit if row["parent"] == parent) == supported
        audit.append(dict(action="DIAGNOSTIC", parent=parent, child="", product="unbridged_legacy_template",
                          payer=t["payer"], recipient=t["recipient"], amount_yen=val(t) - supported,
                          stock_yen=None))
    assert len({x["tx_id"] for x in output}) == len(output)
    return output, audit


def classify(financial_rows, claims, credit_open=None):
    """Use actual realized cash, retaining separate current and SNA reporting legs."""
    if MODE is None:
        return []
    principals = {(r["instrument_id"], r["holder"], r["issuer"]): val(r, "opening_yen") for r in claims}
    bridge = []
    reference = Fraction(MODE["reference_rate"])
    opening_loans = {row["loan_id"]: int(row["principal_yen"]) for row in (credit_open or {}).get("loans", [])}
    opening_loans.update({r['loan_id']:r['principal_yen'] for r in (credit_open or {}).get('homes',[])})
    new_contracts = {}
    for tx in financial_rows:
        if tx["settlement"] in ("credit_interest_cash", "credit_interest_accrued"):
            new_contracts.setdefault(tx["loan_id"], {})[tx["tx_id"]] = val(tx)
    for loan, payments in new_contracts.items():
        principal = opening_loans[loan]
        basis = round(principal * reference / 12)
        for tx_id, interest in spread(basis, payments).items():
            amount = payments[tx_id]
            bridge.append(dict(tx_id=tx_id, payer=("HH" if loan.startswith("H") else "NFC"), recipient="BANK", product="new_loans",
                               opening_stock_yen=principal, cash_interest_yen=amount,
                               sna_property_interest_yen=interest, service_yen=amount-interest,
                               producer="BANK", user=("HH" if loan.startswith("H") else "NFC")))
    # Allocate the pair benchmark once across current accrual and cash.
    grouped={}
    for t in financial_rows:
        if t.get("life_interest") or (t.get('reference_tx_id')=='R01025-I2' and t['settlement'] in ('cash','accrual')):
            grouped.setdefault((t["recipient"],t["payer"]),{})[t["tx_id"]]=val(t)
    benchmarks={}
    for (h,i),payments in grouped.items():
        benchmarks.update(spread(round(principals["loans",h,i]*reference/12),payments))
    for tx in financial_rows:
        if tx.get("life_interest") or (tx.get('reference_tx_id')=='R01025-I2' and tx['settlement'] in ('cash','accrual')):
            amount=val(tx)
            h,i=tx["recipient"],tx["payer"]
            prop=benchmarks[tx["tx_id"]]
            bridge.append(dict(tx_id=tx["tx_id"],payer=i,recipient=h,product="loans",
                         opening_stock_yen=principals["loans",h,i],cash_interest_yen=amount,
                         paid_now_yen=amount if tx["settlement"]=="cash" else 0,
                         sna_property_interest_yen=prop,service_yen=amount-prop,producer=h,user=i))
            continue
        product = tx.get("financial_product")
        bond_due = product == "other_bonds" and tx["settlement"] == "accrual" and tx.get("reference_tx_id") in ("R01025-I3","R01025-I4")
        if not product or (tx["settlement"] != "cash" and not bond_due):
            continue
        payer, recipient = tx["payer"], tx["recipient"]
        amount = val(tx)
        principal = principals.get((product, recipient, payer), 0)
        benchmark = round(principal * reference / 12)
        service = amount - benchmark if product == "loans" else benchmark - amount if product in DEPOSIT else 0
        # Signed values preserve the reference-rate identity without an artificial profit floor.
        loan = product == "loans"
        deposit = product in DEPOSIT
        property_income = amount - service if loan else amount + service if deposit else amount
        assert amount == property_income + (service if loan else -service if deposit else 0)
        bridge.append(dict(tx_id=tx["tx_id"], payer=payer, recipient=recipient, product=product,
                           opening_stock_yen=principal, cash_interest_yen=amount, paid_now_yen=0 if bond_due else amount,
                           sna_property_interest_yen=property_income, service_yen=service,
                           producer=recipient if loan else payer if deposit else "",
                           user=payer if loan else recipient if deposit else ""))
    return bridge


def sector_bridge(rows):
    data = {s: Counter() for s in S}
    for row in rows:
        for sector, sign in ((row["payer"], -1), (row["recipient"], 1)):
            data[sector]["cash_interest"] += sign * row["cash_interest_yen"]
            data[sector]["property_interest"] += sign * row["sna_property_interest_yen"]
        if row["producer"]:
            data[row["producer"]]["fisim_output"] += row["service_yen"]
            data[row["user"]]["fisim_use"] += row["service_yen"]
    assert sum(d["fisim_output"] for d in data.values()) == sum(d["fisim_use"] for d in data.values())
    return [dict(sector=s, cash_interest_yen=d["cash_interest"], property_interest_yen=d["property_interest"],
                 fisim_output_yen=d["fisim_output"], fisim_use_yen=d["fisim_use"],
                 combined_contribution_yen=d["property_interest"] + d["fisim_output"] - d["fisim_use"],
                 reconstruction_residual_yen=d["cash_interest"] - d["property_interest"] - d["fisim_output"] + d["fisim_use"])
            for s,d in data.items()]
