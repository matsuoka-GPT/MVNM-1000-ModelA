"""Monthly price decisions and valuation of actual deliveries."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from engine import val, read

def quantity(row):
    return int(row.get("reference_units",val(row)))

def invoice(units,price):
    return round(units*price)

def affordable_units(units,price,funds):
    low,high=0,units
    while low<high:
        mid=(low+high+1)//2
        if invoice(mid,price)<=funds:low=mid
        else:high=mid-1
    return low

def current_price(t,indices,import_index):
    cell=t["io_cell"]
    if cell.startswith("M/"):return import_index
    # Statistical memo and imputed housing are held at reference valuation.
    if t["settlement"]=="cash" and (cell.startswith("D/") or
            cell.startswith("Y/") and cell.endswith("/domestic_month_yen")):
        return indices[t["supply_industry"]]
    return Fraction(1)

def decision(previous,signals,p,enabled):
    demand=Fraction(p["demand_weight"])*signals.get("demand",0) if enabled.get("demand") else 0
    stock=Fraction(p["inventory_weight"])*signals.get("inventory",0) if enabled.get("inventory") else 0
    # Average overlapping, same-direction shortage signals.
    if demand*stock>0:demand/=2;stock/=2
    cost=Fraction(p["cost_pass_through"])*(signals.get("cost",1)-1) if enabled.get("cost") else 0
    target=max(Fraction(1,10),1+demand+stock+cost)
    desired=Fraction(p["speed"])*(target/previous-1)
    limit=Fraction(p["monthly_limit"])
    actual=max(-limit,min(limit,desired))
    index=Fraction(round(previous*(1+actual)*1000000),1000000)
    assert index>0
    return index,dict(opening_index=float(previous),demand_pressure=float(demand),inventory_pressure=float(stock),
        cost_pressure=float(cost),target_index=float(target),unlimited_change=float(desired),
        actual_change=float(index/previous-1),limit_hit=actual!=desired,price_index=float(index))

def household_quantity(base,index,elasticity):
    value=Decimal(base)*(Decimal(index.numerator)/Decimal(index.denominator))**(-Decimal(str(elasticity)))
    return round(value)

def pooled_stock(opening_units,opening_value,acquired_units,acquired_value,used):
    units=opening_units+acquired_units
    total=opening_value+acquired_value
    assert 0<=used<=units and total>=0
    used_cost=round(Fraction(used*total,units)) if units else 0
    return total-used_cost,used_cost

def cost_index(cost,output,reference_cost,capacity,prior,floor):
    if output<capacity*Fraction(floor):return prior
    return Fraction(cost*capacity,output*reference_cost)

def accounts(tx,inventory,inventory_open,industry,income,d,m,indices,imp,finished_index):
    raw_book_change=0
    raw_current_change=0
    used_nominal=Counter()
    used_book=Counter()
    acquired_book=Counter()
    service_cost=Counter()
    domestic_sales=Counter()
    final_nominal=Counter()
    imports=tax=0
    purchased=Counter()
    for t in tx:
        cell=t["io_cell"];parts=cell.split("/")
        if parts[0] in ("D","M","Y"):
            i=parts[1];j=parts[2];n=val(t)
            if parts[0] in ("D","M"):
                if i in ("F0","F1"):purchased[i,j]+=n
                else:service_cost[j]+=n
            if parts[0]=="D" or (parts[0]=="Y" and parts[-1]=="domestic_month_yen"):
                domestic_sales[i]+=n
            if parts[0]=="Y":final_nominal[j]+=n
            if parts[-1]=="border_month_yen":imports+=n
            if parts[-1] in ("tax_month_yen","import_tax_month_yen"):tax+=n
    costs=[]
    for r in inventory:
        if r["type"]!="materials":continue
        j,i=r["industry"],r["product"]
        opening=inventory_open[j,i,"materials"]["closing_cost_yen"]
        bought=purchased[i,j]
        close,used=pooled_stock(r["opening_units"],int(opening),r["added_units"],bought,r["removed_units"])
        r["closing_cost_yen"]=close
        w=d[i,j]+sum(m[i,j])
        index=(d[i,j]*indices[i]+sum(m[i,j])*imp)/w if w else Fraction(1)
        current_open=invoice(r["opening_units"],index)
        current_close,current_used=pooled_stock(r["opening_units"],current_open,r["added_units"],bought,r["removed_units"])
        r.update(opening_book_yen=opening,acquired_book_yen=bought,used_book_yen=used,
                 current_reference_yen=current_close,valuation_gap_yen=current_close-close)
        raw_book_change+=close-int(opening)
        raw_current_change+=current_close-current_open
        used_nominal[j]+=current_used
        used_book[j]+=used
        acquired_book[j]+=bought
    finished_delta=Counter()
    finished_book_change=0
    for r in inventory:
        if r["type"]!="finished":continue
        j=r["industry"];v=industry[j]
        p=finished_index[j]
        opening=int(inventory_open[j,j,"finished"]["closing_cost_yen"])
        cost=used_book[j]+service_cost[j]+v["compensation"]+v["cfc"] if r["added_units"] else 0
        close,cogs=pooled_stock(r["opening_units"],opening,r["added_units"],cost,r["removed_units"])
        r.update(closing_cost_yen=close,opening_book_yen=opening,acquired_book_yen=cost,used_book_yen=cogs,
                 current_reference_yen=invoice(r["closing_units"],p),valuation_gap_yen=invoice(r["closing_units"],p)-close)
        finished_book_change+=close-opening
        finished_delta[j]=invoice(r["closing_units"]-r["opening_units"],p)
    output=sum(domestic_sales.values())+sum(finished_delta.values())
    uses=sum(used_nominal.values())+sum(service_cost.values())
    expenditure=sum(final_nominal.values())+sum(finished_delta.values())+raw_current_change-imports
    salaries=income["wages"];cfc=income["cfc"];dom_taxes=income["taxes"]
    net=0
    for j,v in industry.items():
        va=domestic_sales[j]+finished_delta[j]-used_nominal[j]-service_cost[j]
        sector_tax=sum(val(t)*(-1 if t["gdp_component"]=="subsidy" else 1) for t in tx
                       if t["buying_industry"]==j and t["gdp_component"] in ("domestic_tax","subsidy"))
        surplus=va-v["compensation"]-v["cfc"]-sector_tax
        net+=surplus
        costs.append(dict(industry=j,material_acquisition_yen=acquired_book[j],material_use_cost_yen=used_book[j],
            service_cost_yen=service_cost[j],compensation_yen=v["compensation"],cfc_yen=v["cfc"],
            production_cost_yen=used_book[j]+service_cost[j]+v["compensation"]+v["cfc"],
            output_units=v["output"],nominal_sales_yen=domestic_sales[j],net_operating_and_mixed_yen=surplus))
    production=output-uses+tax
    distribution=salaries+cfc+dom_taxes+net+tax
    assert production==expenditure==distribution,(production,expenditure,distribution)
    return dict(production_yen=production,expenditure_yen=expenditure,income_yen=distribution,
        nominal_output_yen=output,nominal_inputs_yen=uses,nominal_imports_yen=imports,
        nominal_exports_yen=final_nominal["exports"],nominal_consumption_yen=final_nominal["private_consumption"],
        current_inventory_change_yen=sum(finished_delta.values())+raw_current_change,
        book_change_yen=raw_book_change+finished_book_change,costs=costs)

def feedback(pricing,industry,plans,stocks,orders,costs,basis,current,prior):
    next_signals={}
    for r in costs:
        f=r["industry"];base=basis[f]
        count=industry[f]["output"]
        stock=stocks.get(f,0)
        target=plans[f]["finished_target_units"]
        obs=orders[f]
        available=count+plans[f]["opening_finished_units"]
        prev_cost=Fraction(prior.get(f,{}).get("cost","1"))
        rc=sum(val(base,k) for k in ("domestic_inputs_yen","import_border_inputs_yen","import_tax_inputs_yen","compensation_yen","cfc_yen"))
        ix=cost_index(r["production_cost_yen"],count,rc,val(base,"month_output_yen"),prev_cost,pricing["cost_floor_output_share"])
        # Demand pressure is measured against production plus net drawdown,
        # excluding safety stock reserved for future periods.
        usable=max(0,available-target)
        gap=Fraction(obs-usable,max(val(base,"month_output_yen"),obs,usable,1))
        inv=Fraction(target-stock,max(target,val(base,"month_output_yen"),1)) if f in stocks else Fraction(0)
        next_signals[f]=dict(index=str(current[f]),cost=str(ix),demand=str(gap),inventory=str(inv))
        r.update(unit_cost_yen_per_reference_unit=r["production_cost_yen"]/count if count else None,cost_index=float(ix))
    return next_signals
