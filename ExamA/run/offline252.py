"""Read-only loader for the exact E2 monthly members used by this study."""
import sys,runpy,types,json,gzip,hashlib
from pathlib import Path
from zipfile import ZipFile
src=Path('E2_inputs.zip')
manifest=json.loads(Path('E2_inputs.json').read_bytes())
z=ZipFile(src)
def check():
 assert set(z.namelist())==set(manifest)
 for k,h in manifest.items():assert hashlib.sha256(z.read(k)).hexdigest()==h
def get(case,m):
 return json.loads(gzip.decompress(z.read('long/%s/%s.gz'%(case,m))))
check()
e=types.ModuleType('evidence');e.get=get;e.check=check
sys.modules['evidence']=e
assert sys.argv[1] in ['test_measure252.py','continue252.py','long252.py','extract252.py','detail252.py','summary252.py','restart252.py']
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name='__main__')
