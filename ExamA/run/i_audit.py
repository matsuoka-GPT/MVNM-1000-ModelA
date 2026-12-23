from audit_r import *
O=Path('i');O.mkdir(exist_ok=True)
def write(n,r):dump(str(O/n),r)
def vector(n=0):return np.full(len(M),n,dtype='int64')
def firms(e):
 out=defaultdict(vector)
 for r in e:
  if r['employment_state']=='other_employed':out[r['industry']][int(r['household'][1:])]+=1
 return out
def wages(e):
 # order by industry and settle from that operator's own assets only
 for k,w in sorted(firms(e).items()):
  receive=vector()
  for r in e:
   if r['industry']==k and r['employer']=='HH':receive[int(r['household'][1:])]+=r['contract_yen']
  yield k,alloc(total(receive),w),receive
def internal(e,bal):
 b=bal.copy();debit=vector();credit=vector();pending=[]
 for k,d,r in wages(e):
  z=np.minimum(b,d);b-=z;debit+=z
  c=alloc(total(z),r);credit+=c
  pending.append((k,d-z,r-c))
 return credit,debit,pending
def audit():
 a,s,p=simulate();x=a['cash']+a['demand'];e=json.load(gzip.open('H0/001.gz'))['tables']['employment_people']
 rec,pay,left=internal(e,np.maximum(0,x+s['early']-a['life'])+s['wage'])
 rows=[];details=[]
 for tag,add,sub in [('I0',vector(),vector()),('I1',rec,pay)]:
  y=dict(s,internal_wage=add,business_wage=-sub)
  r=settle(x,y,'early life wage business_wage internal_wage tax social interest late other principal'.split(),True)
  net=sum(y.values())-s['life']-s['principal']-s['interest']
  no=(s['wage']+add)==0;gap=r['gap']>0
  assert total(add)==total(sub) and total(net)==total(sum(sources().values()))
  z=dict(case=tag,negative=count(net<0),zero_tax=count(no&(s['tax']<0)),zero_social=count(no&(s['social']<0)),zero_tax_gap=count(no&gap&(s['tax']<0)),under=count(net<a['life']),gap=count(gap),amount=total(r['gap']),net=total(net),internal=total(add),tax=total(s['tax']),social=total(s['social']),benefits=total(s['early']+s['late']),wage_due=sum(total(t[1]) for t in left) if tag=='I1' else 0)
  print(z);rows.append(z)
  for i,h in enumerate(a['id']):
   details.append(dict(case=tag,id=h,**{k:v[i] for k,v in y.items()},net=net[i],gap=r['gap'][i],gross=sum(t['contract_yen'] for t in e if t['household']==h)))
 assert (rows[0]['gap'],rows[0]['amount'],rows[0]['under'],rows[0]['zero_tax_gap'])==(26,2626179,102,11)
 assert (len(a['id']),total(a['n']),total(financial(a)),len(set(financial(a))),count(financial(a)==0),count(financial(a)+a['house']<a['bank']+a['ofi']),count((financial(a)==0)&(a['bank']+a['ofi']>0)),count(minor),total(a['n'][minor]),count(p[0]['missed']))==(450,1000,7189342412,376,75,67,21,8,9,78)
 write('income_audit',rows);write('income_detail',details)
if __name__=='__main__':audit()
