"""Institutional accounts from economic events and independent ledger cross-checks."""
from collections import Counter
from fractions import Fraction

from engine import S, val
from price_policy import quantity

CURRENT = {"cash", "accrual", "credit_interest_cash", "credit_interest_accrued"}
FIN = ("BANK", "CB", "OFI")


def pair(data, field, payer, recipient, value):
    data[payer][field] -= value
    data[recipient][field] += value


def accounts(tx, bridge, ledger, balances, nominal, gdp, stats, f6_price):
    a = {s: Counter() for s in S}
    previous_fisim = [t for t in tx if t["item"].startswith("FISIM_") and t["settlement"] == "memo"]
    before = {r["tx_id"]: r for r in bridge}
    hh_use = sum(val(t) for t in previous_fisim if t["payer"] == "HH")
    hh_final = sum(val(t) for t in previous_fisim if t["payer"] == "HH" and t["io_cell"].startswith("Y/"))
    hh_share = Fraction(hh_final, hh_use) if hh_use else Fraction()
    final_service = 0
    for t in tx:
        p, q, n = t["payer"], t["recipient"], val(t)
        item, component, mode = t["item"], t["gdp_component"], t["settlement"]
        parts = t["io_cell"].split("/")
        if item in ("actual_inventory_cost_change", "inventory_change"):
            a[p]["book_inventory"] += n
            continue
        if component == "cfc":
            a[p]["cfc"] += n
            continue
        if item.startswith("capital_transfer"):
            if mode in CURRENT:
                pair(a, "capital_transfer", p, q, n)
            continue
        capital = t["category"] == "capital" and bool(t["io_cell"]) and item not in (
            "inventory_border_purchase", "inventory_import_tax")
        if capital:
            a[p]["capital_formation"] += n
            a[q if mode in CURRENT else p]["output"] += n
            continue
        if t["tx_id"] in before:
            r = before[t["tx_id"]]
            pair(a, "property_income", p, q, r["sna_property_interest_yen"])
            if r["producer"]:
                service = r["service_yen"]
                user = r["user"]
                final = round(service * hh_share) if user == "HH" else 0
                final_service += final
                a[r["producer"]]["output"] += service
                a[user]["intermediate"] += service - final
                a[user]["final_use"] += final
            continue
        if mode not in CURRENT or t["instrument"]:
            if mode == "memo" and len(parts) >= 3 and p == q and item not in ("FISIM_intermediate", "FISIM_household"):
                if parts[0] in ("D", "Y") and parts[-1] not in ("tax_month_yen", "import_tax_month_yen"):
                    a[q]["output"] += n
                    a[p]["intermediate" if parts[0] == "D" else "final_use"] += n
            continue
        if component == "compensation" or item.startswith("external_wages"):
            a[p]["compensation_paid"] += n
            a[q]["compensation_received"] += n
        elif component in ("domestic_tax", "subsidy") and not item.startswith("import_tax"):
            pair(a, "production_tax_net", p, q, n)
        elif "interest" in item or "dividend" in item or "property_income" in item:
            pair(a, "property_income", p, q, n)
        elif parts[0] in ("D", "M") or item.startswith("inventory_"):
            a[q]["output"] += n
            a[p]["intermediate"] += n
        elif parts[0] == "Y":
            a[q]["output"] += n
            if parts[2] == "exports":
                a[p]["imports_from_residents"] += n
                a[p]["intermediate"] += n
            else:
                a[p]["final_use"] += n
        else:
            pair(a, "current_transfers_net", p, q, n)
    rows = []
    for r in balances:
        if r["item"] != "net_worth":
            continue
        s = r["sector"]
        d = a[s]
        appreciation = 0
        if s == "NFC":
            # Inventory posts at book cost. Value added uses current replacement prices.
            current = nominal.get("current_inventory_change_yen", stats["inventory"])
            appreciation = d["book_inventory"] - current
            d["output"] += current
        else:
            d["output"] += d["book_inventory"]
        gross_va = d["output"] - d["intermediate"]
        gross_surplus = gross_va - d["compensation_paid"] + d["production_tax_net"]
        primary = gross_surplus + d["compensation_received"] + d["property_income"]
        disposable = primary + d["current_transfers_net"]
        gross_saving = disposable - d["final_use"]
        net_saving = gross_saving - d["cfc"]
        delta = val(r, "closing_yen") - val(r)
        net_lending = gross_saving + d["capital_transfer"] - d["capital_formation"] - d["book_inventory"] + appreciation
        financial_delta = sum((1 if b["side"] == "financial_asset" else -1) *
                              (val(b, "closing_yen") - val(b))
                              for b in balances if b["sector"] == s and b["side"] in ("financial_asset", "liability"))
        if s=="HH" and hasattr(ledger,"retired23"):d["retirement23"]=ledger.retired23
        nw_residual = d["retirement23"] + delta - net_saving - d["capital_transfer"] - appreciation
        rows.append(dict(sector=s, **dict(d), gross_va_yen=gross_va, gross_surplus_yen=gross_surplus,
                         primary_income_yen=primary, gross_disposable_income_yen=disposable, gross_saving_yen=gross_saving,
                         net_saving_yen=net_saving, inventory_valuation_bridge_yen=appreciation,
                         opening_equity_yen=val(r), closing_equity_yen=val(r, "closing_yen"),
                         net_worth_residual_yen=nw_residual, net_lending_yen=net_lending,
                         financial_net_acquisition_yen=financial_delta, finance_residual_yen=financial_delta-net_lending))
    old = sum(val(t) for t in previous_fisim if t["io_cell"].startswith("Y/"))
    old_real = sum(quantity(t) for t in previous_fisim if t["io_cell"].startswith("Y/"))
    real_new = round(Fraction(final_service) / f6_price)
    market = nominal.get("production_yen", gdp[0])
    output = sum(r["service_yen"] for r in bridge)
    corrected = market - old + final_service
    metrics = dict(old_io_nominal_gdp_yen=market, old_io_real_gdp_yen=gdp[0],
                   removed_io_fisim_yen=old, estimated_hh_final_fisim_yen=final_service,
                   estimated_hh_intermediate_ratio=float(1-hh_share), imported_fisim_yen=0,
                   fisim_output_yen=output, fisim_intermediate_use_yen=output-final_service,
                   production_yen=corrected, expenditure_yen=nominal.get("expenditure_yen", gdp[1])-old+final_service,
                   income_yen=nominal.get("income_yen", gdp[2])-old+final_service,
                   real_production_yen=gdp[0]-old_real+real_new, real_expenditure_yen=gdp[1]-old_real+real_new)
    assert metrics["production_yen"] == metrics["expenditure_yen"] == metrics["income_yen"]
    assert metrics["real_production_yen"] == metrics["real_expenditure_yen"]
    return rows, metrics

