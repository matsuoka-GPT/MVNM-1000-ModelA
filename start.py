import sys,shutil,os,json,csv,subprocess,hashlib
from pathlib import Path as P
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as Q
def read(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def write(p,a):
 with open(p,'w',newline='',encoding='utf-8-sig') as h:
  w=csv.DictWriter(h,a[0]);w.writeheader();w.writerows(a)
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
prefix='R6_X2_Z4_V2_D2_S1_R2_G2_B1_C4_'
run=P('ExamA/run')
def path(c):return run/'valid'/(prefix+c)
def launch(c,end,start=0,mode=None,bad=False):
 cmd=[sys.executable,'-B','-u','rev_run.py',str(end),c[-2:] if c[-2:].isdigit() else '42',prefix+c+('_resume' if start else ''),str(start),'6','../J1.json','../R2.json','../K1.json','../C4.json','house23.json']
 f=P('logs',c+str(start)+'.log')
 with f.open('a') as h:r=subprocess.run(cmd,cwd=run,stdout=h,stderr=h,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MV_B4=mode or c.split('_')[0]))
 if bad:return r.returncode!=0 and 'assert q[\'sig\']==signature_i()' in f.read_text()[-500:]
 assert r.returncode==0 and (path(c+('_resume' if start else ''))/f'{end:02}.gz').exists(),c
