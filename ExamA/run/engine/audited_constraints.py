def input_kind(supplier,buyer=None):
    """Classification for the stocked support goods independently traced to IO 111/112→595."""
    if (supplier,buyer)==("F0","F5"):return "T4"
    if supplier in ("F0","F1"):return "T2"
    if supplier=="F2":return "T3"
    if supplier=="F6":return "T4"
    return "T1"

def reserve_own_use(output,supplier,needs):
    """Retain coupled self-use and proportionally ration remaining external buyers."""
    own=needs[supplier]
    external=sum(needs.values())-own
    available=max(0,output[supplier]-own)
    if not external or own>output[supplier]:return None
    return {j:output[j]*available//external for j,n in needs.items() if j!=supplier and n}
