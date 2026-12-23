import sys,csv
sys.path.insert(0,'ExamA/run/engine')
from revenue101 import *
def write(n,a):
 with open(n,'w',newline='') as f:
  w=csv.DictWriter(f,a[0]);w.writeheader();w.writerows(a)
cases=[]
def check(name,v):
 assert v,name
 cases.append(dict(test=name,passed=1))
def tx(i,k,p='HH',q='G',st='cash'):
 return dict(reference_tx_id=i,item=k,payer=p,recipient=q,settlement=st)
for key,name in [('domestic_vat','vat'),('household_income_tax','income'),('corporate_income_tax_nonfinancial','NFC'),('financial_corporation_income_tax','BANK'),('other_production_tax','production'),('import_tax_intermediate','import')]:
 i,p=next(k for k,v in MAP.items() if v[0]==key)
 check(name,receipt(tx(i,key,p))=='tax')
check('house',identify(tx('R00900H','other_production_tax'))[1]=='持家税代理')
check('private',receipt(tx('R00631-G','private_consumption'))=='sales')
check('unknown',receipt(tx('unknown','new_vat_tax'))=='other_receipts')
check('unmatched id',not identify(tx('new','domestic_vat')))
check('wrong payer',not identify(tx('R01014','household_income_tax','NFC')))
check('wrong recipient',not identify(tx('R01014','household_income_tax',q='OFI')))
check('social',receipt(tx('R01018','household_actual_social_contributions_to_G'))=='social_contribution')
check('social recovery',receipt(tx('R00856','contribution_recovery','NFC',st='arrears_payment'))=='social_contribution')
check('reverse',identify(tx('R00552','inventory_import_tax','G','NFC'))[-1]==-1)
check('internal',not identify(tx('R00900H','other_production_tax','G',st='memo')))
check('memo',not identify(tx('R01014','household_income_tax',st='memo')))
check('old debt',identify(tx('R01014','household_recovery',st='arrears_payment'))[1]=='家計所得税')
check('recovery without reference',not identify(tx('unknown','household_recovery',st='arrears_payment')))
check('wrong item',not identify(tx('R01014','private_consumption')))
check('noncash accrual',identify(tx('R01014','household_income_tax',st='accrual'))[0]=='tax')
write('boundaries.csv',cases)
print(len(cases))
