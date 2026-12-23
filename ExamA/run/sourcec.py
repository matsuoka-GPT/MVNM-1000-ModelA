from pathlib import Path
import csv,hashlib,openpyxl,sys
def save(name,rows):
 with open(name+'.csv','w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
  w.writeheader();w.writerows(rows)
def read(p):
 return list(csv.DictReader(open(p,encoding='utf-8-sig')))
if __name__=='__main__':
 import study as s
 src=Path('../../work/step6b1_rev1/inputs')
 rows=[]
 for id in ('i6','si5'):
  path=src/f'2024{id}_jp.xlsx'
  w=openpyxl.load_workbook(path,data_only=True)
  for tab in (w.worksheets[5:10] if id=='i6' else w.worksheets[:1]):
   assert tab['W7' if id=='i6' else 'W8'].value==2015
   for i,r in enumerate(tab.rows,1):
    if i<9-(id=='i6') or not isinstance(r[22].value,(float,int)):continue
    rows.append(dict(file=path.name,sha=hashlib.sha256(path.read_bytes()).hexdigest(),sheet=tab.title,cell='W'+str(i),item=r[0].value,billion=r[22].value,model_yen=round(r[22].value*10**12/127094745/(12 if id=='i6' else 1))))
 save('sna_c',rows)
 a=s.e.get('E2',1)
 tx=[x for x in a['tables']['transaction_results'] if 'NPISH' in (x['payer'],x['recipient'])]
 save('first_c',tx)
 old=[r for r in read('../Er1/np.csv') if r['case']=='E2']
 it=[r for r in read('../Er1/np_items.csv') if r['case']=='E2']
 assert len(old)==120
 for r in old:
  r.update({k:int(v) for k,v in r.items() if k not in ('case','sector')})
  r['redemption']=sum(int(t['yen']) for t in it if t['item']=='jgb_redemption' and int(t['month'])==r['month'])
  r['cash_change']=r['closing']-r['opening']
  r['obligation_gap']=r['receipts']-r['obligations']
  assert r['cash_change']==r['receipts']-r['paid']
  assert r['obligation_gap']==r['net_lending_yen']+r['redemption']==r['cash_change']-r['created']+r['settled']
  assert r['gross_saving_yen']-r['capital_formation']==r['net_lending_yen']
 save('bridge_c',old)
 print({k:sum(r[k] for r in old) for k in ('redemption','net_lending_yen','cash_change','obligation_gap')})
 print([(r['cell'],r['item'],r['model_yen']) for r in rows if r['sheet']=='暦年（４）a' or r['sheet']=='暦年（２）' and r['cell']=='W24'])
