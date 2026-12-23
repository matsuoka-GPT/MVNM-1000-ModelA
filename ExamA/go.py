import sys,subprocess,os,json,gzip,time
from pathlib import Path as P
from concurrent.futures import ThreadPoolExecutor
prefix='R6_X2_Z4_V2_D2_S1_R2_G2_B1'
def path(i,t=''):return P('run/valid')/(prefix+f'_C{i}'+t)
def get(p,m):return json.loads(gzip.decompress((p/f'{m:02}.gz').read_bytes()))
def launch(i,tag,end,start=0):
 name=path(i,tag).name
 with open(name+'.log','x') as log:
  subprocess.run([sys.executable,'-B','rev_run.py',str(end),'42',name,str(start),'6','../G2.json','../R2.json','../B1.json',f'../C{i}.json'],cwd='run',stdout=log,stderr=log,check=True,env=dict(os.environ,OPENBLAS_NUM_THREADS='1'))
 print(name,'done',flush=True)
def run(i):
 if sys.argv[1]=='short':launch(i,'_short',14)
 elif sys.argv[1]=='long':
  assert P('gate.json').is_file()
  launch(i,'',252)
  if (path(i)/'129.gz').exists():launch(i,'_resume',129,126)
if __name__=='__main__':
 with ThreadPoolExecutor(5) as pool:list(pool.map(run,range(5)))
