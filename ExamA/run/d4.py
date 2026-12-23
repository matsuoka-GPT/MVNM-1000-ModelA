from run import *
import probe,sovereign as sv,renew,credit_policy as cp
old=Path('../step6e_rev3D2')
def load(p):return json.loads(gzip.decompress(p.read_bytes()))
def path(n,m):return Path(n)/f'{m}.gz'
main=['M'+str(i) for i in range(5)]
edges=['B'+str(i) for i in range(5)]+['B3noextend','OFF']
extra=['M3repeat','M3resume']
def setup(n):
 configure('FIN_BASE')
 probe.prevent=n!='OFF';probe.improve=probe.advance=row_secondary.enabled=sv.split=False
 sv.mode='C0';sv.rate=0
 lifecycle.mode='B1';lifecycle.length='SHORT' if n in edges else 'BASE'
 renew.policy=0 if n=='OFF' else int(n[1])
 renew.mode=0 if n=='OFF' else 2 if n.endswith('noextend') else 3
 lifecycle.rules['months']=json.loads((E/'life.json').read_bytes())['months'] if n in edges else dict(NFC=[120],HH=[240])
def execute(n):
 setup(n)
 start,end=(1,3) if n in edges else (5,7) if 'resume' in n else (0,12)
 a=load(old/path('B1_L1_SHORT',1)) if n in edges else load(path('M3',start)) if start else verified(source(),'L1',0)
 Path(n).mkdir(exist_ok=True)
 save(path(n,start),dict(state=a['state'],state_sha256=a['state_sha256']))
 for m in range(start+1,end+1):
    assert sim.digest(a['state'])==a['state_sha256']
    probe.log.clear();row_secondary.trace.clear()
    b=step(a['state'],m)
    save(path(n,m),b)
    ref=reference(n,m)
    if ref:
        o=load(ref)
        assert all(raw(b[k])==raw(o[k]) for k in ('state','tables','validation')),(n,m)
    print(n,m,b['tables']['credit_bank'][0]['executed_yen'],flush=True)
    a=b
    if -Ledger(a['state']).b['BANK','equity:net_worth']<=0:break
def reference(n,m):
 if n in extra:return path('M3',m)
 if n in ['M0','B0','OFF']:return old/path(dict(M0='R3',B0='B1_L1_SHORT-R3',OFF='B1_L1_SHORT')[n],m)
if __name__=='__main__':
 with ProcessPoolExecutor(5) as pool:
    for k in sys.argv[1:]:list(pool.map(execute,dict(main=main,edges=edges,extra=extra).get(k,[k])))