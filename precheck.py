from start import *
import gzip
from audB import audit
def factors(c):
 return {r['F']:Q(r['k']) if c=='B1' else Q('1.2360') if c=='B0' else Q(1) for r in read(run/'b4coeff.csv')}
def snap(c,m):return json.load(gzip.open(path(c)/f'{m:02}.gz'))
