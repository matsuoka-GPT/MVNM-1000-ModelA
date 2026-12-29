import sys,os,json
variant=sys.argv[3].split('_')[1] if sys.argv[3].startswith('R6_') and sys.argv[3].split('_')[1] in json.load(open('v.json')) else 'V0'
branch=sys.argv[3].split('_')[1] if sys.argv[3].startswith(('R6_W','R6_X')) else ''
if branch:variant='V4'
policy=json.load(open('v.json'))[variant]
if branch:
 policy['stage_w']=2 if branch.startswith('X') else int(branch[1])
 if branch.startswith('X'):policy['stage_x']=int(branch[1])
 policy['input_sha']=__import__('hashlib').sha256(open('w_io.csv','rb').read()+open('engine/owner_w.py','rb').read()).hexdigest()
case = sys.argv[3].split('_')[2:3]
rule = case[0] if case and case[0] in ('Y1','Y2','Y3') else 'Y0'
if case==['Z4']:rule='Y3'
import sync6
os.environ['MV_TERM']='B' if sys.argv[3].split('_')[4]=='B' else 'D'
sync6.enabled=True
os.environ['MV_REV5'] = rule
if rule != 'Y0': policy['rev5'] = rule
os.environ['MV_HOME']=str(policy.get('stage_w',0))
os.environ['MV_F3']=str(int(policy['payroll']))
if sys.argv[3]=="R1":import ir_core as micro
elif sys.argv[3] in ("R2","R3","R5"):import rev_core as micro
else:import rev_order as micro
import sys,json,gzip,pickle,hashlib,random
from pathlib import Path
exec(Path('offline252.py').read_text().split('assert sys.argv')[0])
from study_g import *
src=Path('study_g.py').read_text();src=src[src.index('def experiment'):];src=src[:src.index(' for m in range(start+1,end+1):')]+' return a,advance\n'
exec(src)
a,adv=experiment('E2:RISDKFEXG:0:12')
# rev7: inherited BANK/NFC only. Keep the schedule in the restart signature.
if case == ['Z4']:
 import lifecycle
 assert lifecycle.mode == 'B1' and lifecycle.length == 'BASE'
 assert lifecycle.rules['months'] == dict(NFC=[120], HH=[240])
 lifecycle.rules['months']['NFC'] = policy['legacy_remaining'] = list(range(66,175,12))
import numpy as np
seed=int(sys.argv[2]);micro.init(seed,int(sys.argv[5]) if len(sys.argv)>5 else 6);micro.folder=Path('valid')/sys.argv[3];micro.folder.mkdir(exist_ok=True)
policy['recovery_eligible']=True
import capital_policy as vint
vstage=sys.argv[3].split('_')[3] if len(sys.argv[3].split('_'))>3 else ''
if case == ['Z4']:
 assert vstage in ('V1','V2')
 policy['vintage']=[vstage, vint.version()]
policy['housing']=variant not in ('V0','V1')
import family12
policy['family12']=hashlib.sha256(Path('swaps.csv').read_bytes()+Path('family12.py').read_bytes()+Path('engine/'+('credit_B.json' if os.environ['MV_TERM']=='B' else 'credit_config.json')).read_bytes()).hexdigest()
family12.prepare(a,micro.folder)
import sovereign
caps=sovereign.cfg
if len(sys.argv)>6:caps.update(json.loads(Path(sys.argv[6]).read_bytes()))
if (caps['monthly_percent'],caps['separate_refinance'])!=(10,False):
 policy['jgb16']=[caps['monthly_percent'],caps['separate_refinance']]
if len(sys.argv)>7:
 policy['reserve18']=vint.reserve18=json.loads(Path(sys.argv[7]).read_bytes())
 policy['code18']=hashlib.sha256(Path('engine/capital_policy.py').read_bytes()).hexdigest()
if len(sys.argv)>8:
 import renew
 policy['bank19']=json.loads(Path(sys.argv[8]).read_bytes())
 renew.consolidate22=policy['bank19'].get('consolidate22',False)
 if type(renew.consolidate22)!=bool:raise ValueError('consolidate22')
 renew.common_floor19=policy['bank19']['common_floor']
 policy['code19']=hashlib.sha256(Path('engine/renew.py').read_bytes()).hexdigest()
if len(sys.argv)>9:
 import credit_policy as cp20
 policy['credit20']=cp20.rules=json.loads(Path(sys.argv[9]).read_bytes())
 policy['code20']=hashlib.sha256(Path('engine/credit_policy.py').read_bytes()+Path('engine/simulate.py').read_bytes()).hexdigest()
if 'annual_coupon' in caps:policy['coupon21']=sovereign.coupon_fields()
if len(sys.argv)>10:
 import renew23
 policy['h23']=json.loads(Path(sys.argv[10]).read_bytes().decode('utf-8-sig'))
 policy['schema26']='advance-refund-v1.1'
 policy['sha23']=hashlib.sha256(b''.join(Path('engine/'+f+'.py').read_bytes() for f in ('activity','simulate','credit_policy','engine'))+Path('renew23.py').read_bytes()+Path('sync6.py').read_bytes()+Path('engine/integrated_accounts.py').read_bytes()).hexdigest()
 renew23.init(policy['h23'])
import b4
if b4.active:policy["b4"]=b4.digest
policy['need_mode']=micro.experiment
policy['aid5']=__import__('hashlib').sha256(Path('aid5.py').read_bytes()+Path('bridge6.py').read_bytes()).hexdigest()
micro.policy=policy
micro.configure(sys.argv[3].split('_')[0]);micro.install()
out=Path('valid')/sys.argv[3];out.mkdir(exist_ok=True)
start=int(sys.argv[4]) if len(sys.argv)>4 else 0
def signature_i(old=False):
 return hashlib.sha256(b''.join(Path(n).read_bytes() for n in ['i_config.json','ir_config.json','parent_order.txt' if old else Path(micro.__file__).name,'settings_r.json','rev1/book.sha256'])+json.dumps(policy).encode()+(str(seed)+sys.argv[3].split('_')[0]).encode()).hexdigest()
def checkpoint(m):
 return out/('%02d.gz'%m)
def restore(path):
 global a
 q=json.loads(gzip.decompress(path.read_bytes()))
 if case!=['Z4']:
  month,digest=json.load(open('parent.json'))[path.parent.name]
  assert start==month and hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()==digest
  assert q['sig']==signature_i(True)
  guard(q['engine'],'a8f4a130a4e337324204689e11f325b0afc9d05165a1786bc8d6e80fa709d7a4',start)
  q['engine']['signature']=a['signature']
 else:assert q['sig']==signature_i()
 if 'vintage' in policy:
  assert vint.digest(q['ages'])==q['ages_sha']
  vint.prior=q['ages']
 if vint.reserve18:
  assert vint.digest(q['cost18'])==q['cost18_sha'] and len(q['cost18'])==min(start,vint.reserve18['window'])
  vint.history18=q['cost18']
 a=q['engine']
 micro.A={k:np.array(v) for k,v in q['a'].items()}
 micro.prior={k:np.array(v) for k,v in q['prior'].items()}
 micro.templates=q['templates']
if start:restore(Path('valid/'+sys.argv[3].removesuffix('_resume'))/('%02d.gz'%start))
if int(sys.argv[1])>12 or case==['Z4']:__import__('fast_y').install()
import watch17
stop17=json.loads(Path('watch17.json').read_bytes())['stop_on_red']
last17=watch17.restore(Path('valid/'+sys.argv[3].removesuffix('_resume'))/('%02d.gz'%start),start,stop17)
rng=random.getstate()
for m in range(start+1,int(sys.argv[1])+1):
 print('start',m,flush=True)
 if 'vintage' in policy:vint.prepare(a['state'],m,vstage)
 import bridge6,simulate,copy
 assert simulate.digest(a["state"])==a["state_sha256"]
 a=dict(a,state=copy.deepcopy(a["state"]))
 capital6=bridge6.bridge(micro.A,a["state"],m)
 a["state_sha256"]=simulate.digest(a["state"])
 b=__import__("aid5").resolve(adv,a,m,micro,out)
 A=micro.A;D=micro.D
 def amount(side,item):return next(int(r['amount_yen']) for r in b['state']['balance_sheet'] if r['sector']=='HH' and r['side']==side and r['item']==item)
 def fa(item):return amount('financial_asset',item)
 for key,item in [('cash','currency / CB'),('demand','bank_transaction_deposit / BANK'),('term','bank_time_deposit / BANK'),('bank','loans / BANK'),('ofi','loans / OFI')]:
  real=amount('liability',item) if key in ['bank','ofi'] else fa(item)
  if key=='demand':real-=micro.total(A['ringfenced'])+micro.total(A['firm'])
  assert micro.total(A[key])==real,(key,micro.total(A[key]),real,real-micro.total(A[key]))
 for k,x in micro.prior.items():
  y=amount('liability',k+' / '+micro.templates[k]['recipient'])
  assert micro.total(x)==y,(k,y,micro.total(x))
 for k,v in b['validation'].items():
  if 'residual' in k:assert not v,(k,v)
 assert rng==random.getstate()
 h=amount('nonfinancial_asset','housing')
 tx=b['tables']['transaction_results']
 memo=sum(r['amount_yen'] for r in tx if r['payer']=='HH' and r['item']=='housing_investment' and r['settlement']=='memo')
 if 'h23' in policy:
  D['memo_house']=D['memo23']
  assert sum(D['memo_house'])==memo
 else:
  D['memo_house']=micro.share(memo,A['house']) if not policy['payroll'] or variant=='V1' else D['self_build']+D['ordered']
  assert sum(D['memo_house'])==memo
  gross=A['house']+D['housing']+D['memo_house']
  D['house_cfc']=micro.share(micro.total(gross)-h,A['house'])
  A['house']=gross-D['house_cfc']
 if policy.get('stage_x'):
  D['owner_open']=A['owner'].copy()
  A['owner']|=micro.acquired(D['housing']+D['memo_house'],A['house'])
 assert micro.total(A['house'])==h and min(A['house'])>=0
 payload=dict(capital6=capital6,engine=b,a={k:v.tolist() for k,v in A.items()},prior={k:v.tolist() for k,v in micro.prior.items()},templates=micro.templates,d={k:v.tolist() for k,v in D.items()},sig=signature_i())
 if 'vintage' in policy:
  vint.prior=vint.commit(b,m)
  payload.update(ages=vint.prior,ages_sha=vint.digest(vint.prior))
 if vint.reserve18:
  obs=vint.expense18(tx,b['tables']['constraint_events'])
  vint.history18=(vint.history18+[obs])[-vint.reserve18['window']:]
  payload.update(cost18=vint.history18,cost18_sha=vint.digest(vint.history18))
 data=json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
 last17=watch17.observe(last17,m,b,stop17)
 checkpoint(m).write_bytes(gzip.compress(data,compresslevel=1,mtime=0))
 print('ok',m,hashlib.sha256(data).hexdigest(),b['validation']['integrated_gdp_yen'],micro.total(D['arrears']),flush=True)
 if watch17.commit(checkpoint(m),last17,stop17):
  print('research_end',m,last17['reason'],flush=True)
  break
 a=b

