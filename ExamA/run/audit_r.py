from model_r import *
base=Path('rev1');base.mkdir(exist_ok=True)
def out(name,rows):dump(str(base/name),rows)
def tab(name,**cols):
 out(name,[dict(id=h,**{k:v[i] for k,v in cols.items()}) for i,h in enumerate(a['id'])])
def count(mask):return int(np.count_nonzero(mask))
def stat(x):
 y=sorted(map(int,x));n=len(y);v=sum(y)
 return dict(mean=v/n,median=np.median(y),maximum=max(y),different=len(set(y)),same=max(Counter(y).values()),same_positive=max(Counter(t for t in y if t).values()),gini=sum((2*i+1-n)*t for i,t in enumerate(y))/(n*v),**{'top'+str(k):sum(y[-math.ceil(n*k/100):])/v for k in [1,5,10,20]},bottom50=sum(y[:n//2])/v)
def desc(a,s,p):
 f=financial(a);d=a['bank']+a['ofi'];li=f-a['term'];life=a['life'];ds=-s['principal']-s['interest']
 return dict(**stat(f),zero=count(f==0),zero_debt=count((f==0)&(d>0)),zero_owner=count((f==0)&a['owner']),negative=count(f+a['house']<d),under1=count(li<life),under3=count(li<3*life),year=count(li>=12*life),L2under1=count(li<life+ds),L2under3=count(li<3*(life+ds)),L2year=count(li>=12*(life+ds)),**{'S'+str(j):count(t['end_due']) for j,t in enumerate(p)},gap=count(p[0]['gap']))
def signature_r(a):return digest(Path('settings_r.json').read_bytes()+signature(a).encode())
def resume(path,sig):
 with np.load(path,allow_pickle=False) as q:b=dict(q)
 check_ids(b['id'],[m['id'] for m in M])
 if signature_r(b)!=sig:raise ValueError('signature')
 return b
if __name__=='__main__':
 old=build();a,s,p=simulate();n=a['n'];id=a['id'];d=a['bank']+a['ofi'];f=financial(a);x=f-a['term'];life=a['life'];ds=-s['principal']-s['interest'];net=f+a['house']-d
 inc=sum(sources().values());assert total(inc+s['interest'])==136094261
 out('household_master',[dict(**m,group=r['group'],owner=a['owner'][i],quintile=a['quintile'][i]) for i,(m,r) in enumerate(zip(M,read('results_h/household_master.csv')))])
 out('household_structure_changes',[dict(**r,new_household=r['household'],changed=False) for r in read('L252_initial_people.csv')])
 tab('household_dependency',minor_only=minor,guardian=['unknown']*len(n),route=np.where(minor,'hold independent payment','review at rev2i'),m2=a['income'],benefits=s['early']+s['late'],house=a['house'],life=life)
 tab('household_assets',**{k:a[k] for k in ['cash','demand','term','house']})
 tab('household_liabilities',bank=a['bank'],ofi=a['ofi'])
 tab('household_balance_sheet',financial=f,assets=f+a['house'],debt=d,net=net)
 tab('asset_distribution',before=financial(old),after=f,band=band(f),income=a['income'],debt=d,net=net)
 out('asset_concentration',[dict(case=j,amount=k,households=u) for j,b in [('H0',old),('H5',a)] for k,u in sorted(Counter(financial(b)).items())])
 tab('liquidity_distribution',before=old['cash']+old['demand'],now=x,conditional=a['term'],**{k:np.divide(a[k],f,out=np.zeros(len(n)),where=f>0) for k in ['cash','demand','term']},positive=f>0)
 raw=costs(a);ind=raw.sum(axis=0);C=total(life)
 scaled=np.array([alloc(int(life[i]),raw[:,i]) for i in range(len(n))]).T
 tab('essential_living_cost',n=n,old=old['life'],fixed_variable=alloc(C,17975+40202*n),sqrt=alloc(C,np.rint(1e6*np.sqrt(n))),independent=ind,selected=life,**dict(zip(['food','rent_proxy','repair','utilities','health','communication','education'],scaled)))
 tab('living_months',L1=x/life,L2=x/(life+ds),L3=['unknown']*len(n),contract=ds)
 out('months_bands',[dict(indicator=k,**{'band'+str(i):int(v) for i,v in enumerate(np.bincount(np.searchsorted([1,3,6,12,24,60],x/y,side='right'),minlength=7))},covered=0,unknown=0) for k,y in [('L1',life),('L2',life+ds)]]+[dict(indicator='L3',**{'band'+str(i):0 for i in range(7)},covered=0,unknown=len(n))])
 out('payment_sequence',[dict(case='S'+str(j),id=h,opening=x[i],net_before_service=inc[i],**{k:v[i] for k,v in s.items()},**{k:v[i] for k,v in t.items()}) for j,t in enumerate(p) for i,h in enumerate(id)])
 missed=p[0]['missed']>0;gap=p[0]['gap']>0
 flags=dict(A=missed&~gap,B=gap&(inc<life),C=gap&(ds>0)&(inc+x>=life),D=missed&(f==0),E=minor&missed,F=missed&(d>0))
 flags['G']=sum(v.astype(int) for v in flags.values())>1
 tab('initial_shortage',**flags,missed=p[0]['missed'],gap=p[0]['gap'],income_under=inc<life,under_service=inc<life+ds)
 out('shortage_causes',[dict(flag=k,count=count(v),order_only=count(v&flags['A']),gap=count(v&gap)) for k,v in dict(**flags,all=missed,income_under=inc<life,under_service=inc<life+ds).items()])
 out('focus',[dict(case=j,group=k,n=count(v),missed=count(v&(ps[0]['missed']>0)),gap=count(v&(ps[0]['gap']>0))) for j,b,ps in [('H0',old,simulate(case=0)[2]),('H5',a,p)] for k,v in dict(zero=financial(b)==0,zero_debt=(financial(b)==0)&(d>0),zero_owner=(financial(b)==0)&b['owner'],negative=financial(b)+b['house']<d,no_work=col('workers')==0,elderly=col('old')==n,minor=minor,under1=financial(b)-b['term']<b['life']).items()])
 out('condition_comparison',[dict(case='H'+str(j),**desc(*simulate(case=j))) for j in range(6)])
 sens=[];rep=[]
 for seed in cfg['seeds']:
  for tail in [cfg['tail'],cfg['alternative']]:
   b,t,ps=simulate(seed,5,tail);sig=signature_r(b)
   assert sig==signature_r(prepare(seed,5,tail))
   sens.append(dict(seed=seed,tail=tail,**desc(b,t,ps)))
   rep.append(dict(seed=seed,tail=tail,signature=sig,repeated=True))
 out('seed_sensitivity',sens);out('reproducibility',rep)
 np.savez(base/'book.npz',**a);sig=signature_r(a);(base/'book.sha256').write_text(sig)
 b=resume(base/'book.npz',sig)
 rows=read('results_h/sector_reconciliation.csv')
 for i,r in enumerate(rows):
  k=r['column'];v=total(b[k]) if k else 0
  assert v+int(b['unallocated'][i])==int(r['amount_yen']) and r['mirror'] in ('',r['amount_yen'])
  r.update(assigned=v,unassigned=b['unallocated'][i],residual=0)
 out('sector_reconciliation',rows)
 assert total(net)+sum((-1 if r['side']=='liability' else 1)*int(r['unassigned']) for r in rows)==20411513998
 out('allocation_validation',[dict(case=j,**{k:total(v[k])-total(old[k]) for k in ['cash','demand','term','house','bank','ofi','life']}) for j in range(6) for v in [prepare(cfg['seeds'][0],j,cfg['tail'])]])
 out('statistical_validation',[dict(**r,rev1=count(band(f)==int(r['band']))) for r in read('results_h/bands.csv') if r['item']=='savings'])
 reg=[]
 for m in range(7):
  for ext in ['gz','json'] if m else ['gz']:
   data=[Path(j,f'{m:03}.{ext}').read_bytes() for j in ['off','on','H0']]
   if ext=='gz':data=list(map(gzip.decompress,data))
   hashes=list(map(digest,data));assert len(set(hashes))==1
   reg.append(dict(month=m,ext=ext,off=hashes[0],on=hashes[1],prior=hashes[2]))
 out('regression_test',reg)
 print(total(ind),[life[n==j].mean() for j in [1,4]],desc(a,s,p))
