from go import *
from phase import save,rows
def call(t,end,start=0):
 name=path(4,t).name
 with open(name+'.log','x') as f:
  subprocess.run([sys.executable,'-B','rev_run.py',str(end),'42',name,str(start),'6','../J1.json','../R2.json','../K1.json','../C4.json']+([] if t=='_base' else ['house23.json']),cwd='run',stdout=f,stderr=f,check=True,env=dict(os.environ,OPENBLAS_NUM_THREADS='1'))
def cmp(l,r,months,old=False):
 import hashlib
 out=[]
 for m in months:
  a,b=get(l,m),get(r,m)
  if old:
   for v in (a,b):v.pop('sig');v['engine'].pop('signature')
  assert a==b,(m,[k for k in a['engine'] if a['engine'][k]!=b['engine'][k]])
  out.append(dict(m=m,equal=True,hash=hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()))
 return out
if __name__=='__main__':
 if sys.argv[1]=='short':
  with ThreadPoolExecutor(2) as ex:list(ex.map(lambda t:call(t,12),['_base','_short']))
  save('base.csv',cmp(path(4,'_base'),P('../V22')/path(4),range(1,13),True))
 elif sys.argv[1]=='long':
  assert len(rows('base.csv'))==len(rows('shortchecks.csv'))==12 and rows('tests.csv')
  call('',252)
  save('short.csv',cmp(path(4,'_short'),path(4),range(1,13)))
  if (path(4)/'129.gz').exists():
   call('_resume',129,126)
   save('resume.csv',cmp(path(4,'_resume'),path(4),range(127,130)))

