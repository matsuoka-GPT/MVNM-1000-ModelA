from d4 import *
import financial_reconstruction as fr
rates=json.loads(Path('rates.json').read_bytes())
def select(case):
 fr.managed=True
 setup('M3')
 renew.common=True;renew.window=12
 fr.MODE.update(rates[case])
 cp.reference.cache_clear()
 return sha(raw(fr.MODE))
def go(n):
 case='L2' if n in ('repeat2','resume2') else n
 config=select(case)
 start,end=(8,10) if n=='resume2' else (0,12)
 a=load(path('L2',8) if start else Path('references/start.gz'))
 if start:assert a['config']==config
 folder=Path(n);folder.mkdir(exist_ok=True)
 record=folder/'config.json'
 if record.exists():assert json.loads(record.read_bytes())==fr.MODE
 record.write_bytes(raw(fr.MODE))
 save(path(n,start),dict(state=a['state'],state_sha256=a['state_sha256'],config=config))
 for m in range(start+1,end+1):
    assert sim.digest(a['state'])==a['state_sha256']
    probe.log.clear();row_secondary.trace.clear()
    b=step(a['state'],m)
    if n=='L0':assert raw(b)==raw(load(path('K1run',m)))
    b['config']=config
    if n=='resume2':assert raw(b)==raw(load(path('L2',m)))
    save(path(n,m),b)
    print(n,m,flush=True);a=b
    if -Ledger(a['state']).b['BANK','equity:net_worth']<=0:break
if __name__=='__main__':
 with ProcessPoolExecutor(5) as pool:list(pool.map(go,sys.argv[1:] or list(rates)+['repeat2']))