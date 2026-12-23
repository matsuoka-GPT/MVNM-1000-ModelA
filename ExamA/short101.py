from run23 import *
P('run/valid').mkdir(exist_ok=True)
call('_short',12)
call('_short_resume',12,10)
save('shortresume.csv',cmp(path(4,'_short'),path(4,'_short_resume'),[11,12]))
for args in [['audit26.py','short'],['check261.py']]:subprocess.run([sys.executable,'-B',*args],check=True)
