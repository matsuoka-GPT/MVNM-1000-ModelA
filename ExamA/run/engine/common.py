from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
import csv
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parent
IN=ROOT/"inputs"
OUT=ROOT/"deliverables"
OUT.mkdir(exist_ok=True)
F=tuple(f"F{i}" for i in range(7))
S=("HH","NFC","G","BANK","CB","OFI","NPISH","ROW")
DATE="2015-12-31"
SCALE=Fraction(1000,127094745)
def read(name):
    with (IN/f"step6a_{name}.csv").open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def save(name,rows):
    with (OUT/f"step6b1_{name}.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
def quant(v):
    return Fraction(Decimal(str(round(v,1)))) if isinstance(v,(int,float)) else Fraction()
def yen(value,flow=False):
    return round(value*1_000_000_000*SCALE/(12 if flow else 1))
def apportion(amount,weights):
    if not amount:
        return [0]*len(weights)
    assert sum(weights)>0 and all(w>=0 for w in weights)
    quotas=[Fraction(amount)*w/sum(weights) for w in weights]
    out=[q//1 for q in quotas]
    for i in sorted(range(len(quotas)),key=lambda i:(out[i]-quotas[i],i))[:amount-sum(out)]:
        out[i]+=1
    return out
@lru_cache(None)
def sheet(id,name=None):
    b=load_workbook(IN/f"2024{id}_jp.xlsx",read_only=True,data_only=True)
    try:return list((b[name] if name else b.worksheets[0]).values)
    finally:b.close()
def sna(id,name,idx,column=22):
    return quant(sheet(id,name)[idx][column])

