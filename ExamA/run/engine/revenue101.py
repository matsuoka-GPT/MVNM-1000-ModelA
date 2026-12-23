"""Government observation only. Do not alter transactions or balances."""
from pathlib import Path
import csv
with Path(__file__).with_name('revenue101.csv').open(encoding='utf-8-sig') as f:
    MAP={(x['id'],x['payer']): (x['item'],x['group'],x['name']) for x in csv.DictReader(f)}
def identify(t):
    p,q=t['payer'],t['recipient']
    reverse=(p,q,t['item'],t['settlement'])==('G','NFC','inventory_import_tax','cash')
    if reverse:p,q=q,p
    if q!='G' or p=='G' or t['settlement'] not in ('cash','accrual','arrears_payment'):return
    found=MAP.get((t.get('reference_tx_id'),p))
    if not found:return
    name,group,title=found
    if t['item']!=name:
        if t['settlement']!='arrears_payment':return
        if not ((p=='HH' and t['item']=='household_recovery') or
                (name=='employer_actual_gov' and t['item']=='contribution_recovery')):return
    return group,title,p,-1 if reverse else 1
def receipt(t):
    a=identify(t)
    if a:return a[0]
    if t['item']=='net_JGB_issue':return 'primary_bond'
    if t['item'] in ('private_consumption','domestic_input','household_external','private_gfcf_incl_housing','exports','public_gfcf'):return 'sales'
    return 'other_receipts'
