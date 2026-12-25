"""Read-only, phase-ordered procurement and cash forecasts for NFC credit."""
from collections import Counter
from engine import F, apportion, spread
from audited_constraints import input_kind
from extensions import input_cap, lot_need
from revision import buyer_rates


def allocate(supply, requests):
    return spread(min(max(0, supply), sum(requests.values())), requests)


def goods_delivery(requests, finished):
    """Allocate each opening pool once, and keep import duties tied to deliveries."""
    result = {}
    for i, available in finished.items():
        demand = {j: requests[i, j][0] for j in F}
        domestic = allocate(available, demand)
        for j, n in domestic.items():
            _, border, duty = requests[i, j]
            result[i, j] = (n, border, duty if border else 0)
    return result


def services_capacity(output, demand, services):
    """Bound the shared essential-service pools using existing proportional rationing."""
    for _ in range(64):
        candidate = dict(output)
        for i in services:
            total = sum(demand(i, j, output[j])[0] for j in F)
            if total > output[i]:
                for j in F:
                    if demand(i, j, output[j])[0]:
                        candidate[j] = min(candidate[j], output[j] * output[i] // total)
        if candidate == output:
            return output
        output = candidate
    # Conservative fallback. Remove unsupported buyers of binding services until
    # the remaining subset is feasible. Each pass eliminates at least one buyer.
    while True:
        blocked = {j for i in services
                   if sum(demand(i, b, output[b])[0] for b in F) > output[i]
                   for j in F if demand(i, j, output[j])[0]}
        if not blocked:
            return output
        output = {j: 0 if j in blocked else n for j, n in output.items()}


def procurement(raw, finished, monthly_input, plan, targets, import_limits, reserve, final_take, quantity,
                cost, substitute_imports, outside_budget=None):
    """Approximate the real sequence on private quantity copies, without posting transactions."""
    materials = dict(raw)
    inventory = dict(finished)
    trace = []
    payments = []
    services = tuple(i for i in F if i not in inventory and input_kind(i) == "T1")
    goods = tuple(inventory)
    outside = dict(outside_budget or {})

    def outside_charges(i,j,values):
        return {f:n for f,n in cost(i,j,values).items() if f in outside}

    def fund_outside(allocations, update=False):
        if not outside:
            return allocations
        charges={key:outside_charges(*key, values) for key,values in allocations.items()}
        rates=buyer_rates(charges,outside)
        funded={key:tuple(int(q*rates[key]) for q in values) for key,values in allocations.items()}
        fit_outside(funded, outside, outside_charges)
        if update:
            for key,values in funded.items():
                for f,n in outside_charges(*key,values).items():
                    outside[f]-=n
                    assert outside[f]>=0
        return funded

    def record(phase, stage, requests, allocations):
        for (i, j), asked in requests.items():
            delivered = allocations[i, j]
            yen = cost(i, j, delivered).get(j,0)
            if any(asked) or any(delivered):
                trace.append(dict(phase=phase, stage=stage, supplier=i, industry=j,
                    requested_domestic=asked[0], requested_import=asked[1], requested_tax=asked[2],
                    estimated_domestic=delivered[0], estimated_import=delivered[1], estimated_tax=delivered[2],
                    nfc_payment_yen=yen))
            if yen:
                payments.append((phase, j, stage, yen))

    for k in range(4):
        phase = (k+1)*10
        required = {(i, j): monthly_input(i, j, k) for i in F for j in F}
        requests = {(i, j): apportion(lot_need(sum(required[i, j]), materials[i, j]), required[i, j])
                    for i in goods for j in F}
        delivered = goods_delivery(requests, inventory)
        for (i, j), (dom, border, duty) in delivered.items():
            maximum, max_duty = required[i, j][1:]
            extra = min(maximum-border, requests[i, j][0]-dom) if substitute_imports else 0
            if extra:
                delivered[i, j] = (dom, border+extra, duty+extra*max_duty//maximum)
        delivered = fund_outside(delivered, update=True)
        for (i,j), values in delivered.items():
            inventory[i] -= values[0]
            materials[i, j] += sum(values)
        record(phase, "materials", requests, delivered)
        scheduled = {j: quantity(plan[j], k) for j in F}
        output = dict(scheduled)
        for j in F:
            for i in goods:
                if input_kind(i, j) != "T4":
                    output[j] = min(output[j], input_cap(scheduled[j], sum(required[i, j]), materials[i, j]))
        def service(i, j, out):
            return tuple(n*out//scheduled[j] if scheduled[j] else 0 for n in required[i, j])
        requested_services={(i,j):service(i,j,output[j]) for i in services for j in F}
        if outside:
            charges={j:Counter() for j in F}
            for (i,j),values in requested_services.items():
                charges[j].update(outside_charges(i,j,values))
            rates=buyer_rates(charges,outside)
            output={j:int(n*rates[j]) for j,n in output.items()}
        output = services_capacity(output, service, services)
        for j in F:
            for i in goods:
                used = sum(required[i, j])*output[j]//scheduled[j] if scheduled[j] else 0
                materials[i, j] -= min(used, materials[i, j])
        nominal_services = {(i,j): required[i,j] for i in services for j in F}
        supplied_services = {(i,j): service(i,j,output[j]) for i,j in nominal_services}
        supplied_services=fund_outside(supplied_services,update=True)
        record(phase+1, "services", nominal_services, supplied_services)
        for i in goods:
            inventory[i] = max(0, inventory[i]+output[i]-quantity(final_take[i], k))

    replenishment = {(i,j): apportion(lot_need(0,materials[i,j],targets[i,j]), import_limits[i,j])
                     for i in goods for j in F}
    capped = {}
    for (i,j), (dom, border, duty) in replenishment.items():
        imported = min(border, quantity(import_limits[i,j][1],0))
        capped[i,j] = (dom,imported, duty*imported//border if border else 0)
    delivered = goods_delivery(capped, {i:max(0,inventory[i]-reserve[i]) for i in goods})
    record(49, "replenishment", replenishment, fund_outside(delivered,update=True))
    return payments, trace, outside


def cash_path(opening, expenses, receipts, debt_reserve):
    """Size operating funding by the greatest cash trough before a receipt.
    
    Reserve at most today's money for debt. Debt alone never generates a draw.
    At each phase, payments precede collections if ordering is unknown.
    """
    usable = max(0, opening-debt_reserve)
    cumulative = 0
    peak = 0
    trace = []
    for phase in sorted(expenses.keys() | receipts.keys()):
        paid = expenses.get(phase, 0)
        received = receipts.get(phase, 0)
        cumulative += paid
        peak = max(peak, cumulative)
        low = usable-cumulative
        cumulative -= received
        trace.append(dict(phase=phase, payment_yen=paid, expected_receipt_yen=received,
                          before_receipt_yen=low, ending_forecast_yen=usable-cumulative,
                          shortage_yen=max(0,-low)))
    return peak, trace


def receipt_plan(previous, cash, demand_multiplier, output_ratio, absorb_shock):
    """Project only already-observed non-NFC domestic final cash receipts.
    
    Each external payer's current opening capacity is shared once. No forecast
    payment from an NFC is used to finance another NFC.
    """
    remaining = dict(cash)
    receipts = {f:Counter() for f in F}
    for row in previous:
        payer = row["payer"]
        f = row["industry"]
        scale = demand_multiplier if absorb_shock(row["io_cell"]) else 1
        n = min(remaining[payer], int(row["yen"]*scale*output_ratio[f]))
        remaining[payer] -= n
        receipts[f][row["phase"]] += n
    return receipts


def fit_outside(funded, limits, charges):
    # Check all payers again after integer prices and largest-remainder splits.
    original = funded.copy()
    while True:
        bills = {key: charges(*key, v) for key,v in funded.items()}
        over = next((f for f in sorted(limits)
                     if sum(row.get(f,0) for row in bills.values()) > limits[f]), None)
        if over is None:
            return
        for key in sorted(funded, reverse=True):
            if not bills[key].get(over,0):
                continue
            d,b,t = funded[key]
            if b and charges(*key,(0,b,t)).get(over,0):
                b -= 1
                t = original[key][2]*b//original[key][1]
            elif d:
                d -= 1
            elif b:
                b -= 1
                t = original[key][2]*b//original[key][1]
            else:
                raise AssertionError(('tax without base',key))
            funded[key] = d,b,t
            break
        else:
            raise AssertionError(('no reducible order',over))
