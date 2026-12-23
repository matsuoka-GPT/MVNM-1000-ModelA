"""Inventory coverage and a resource-bounded restart candidate."""
from fractions import Fraction

def inventory_goal(initial, shipments, forecast):
    return round(Fraction(initial*forecast,shipments)) if shipments else 0

def observed_demand(shipped, funded_shortfall):
    return shipped + funded_shortfall

def proportional_restart(capacity, plan, requirements):
    # Use the full planned mix as a feasible seed, reduced to available resources.
    # Eliminate transitively infeasible buyers before calculating the scale.
    active={f for f,n in capacity.items() if n and plan[f]}
    while True:
        lost={buyer for (seller,buyer),need in requirements.items()
              if need and buyer in active and seller not in active}
        if not lost:break
        active-=lost
    proportion=min((Fraction(capacity[f],plan[f]) for f in active),default=Fraction(0))
    result={f:int(n*proportion) if f in active else 0 for f,n in plan.items()}
    return result
