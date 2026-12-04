import sys, json, shutil
from pathlib import Path
ROOT=Path(sys.argv[1]); sys.path.insert(0,str(ROOT))
import modules.fire.fire as F
v, down, lam, tag = float(sys.argv[2]), sys.argv[3]=='1', float(sys.argv[4]), sys.argv[5]
ign = json.loads(sys.argv[6]) if len(sys.argv)>6 else None
F.V_SMOKE_MPS, F.DOWNWARD_ON, F.LAMBDA_M = v, down, lam
import main
sc=json.load(open(ROOT/'data/scenario.json'))
if ign: sc['ignition']=ign['ignition']; sc['clock']=ign.get('clock',sc['clock'])
p=Path.home()/f'w05/lab/scn_{tag}.json'; json.dump(sc,open(p,'w'))
main.main(str(p))
out=Path.home()/f'w05/lab/out_{tag}'; out.mkdir(exist_ok=True)
for n in ('result.json','people.json'): shutil.copy(ROOT/'output'/n, out/n)
import collections
P=json.load(open(out/'people.json')); R=json.load(open(out/'result.json'))
L=P['agents'] if 'agents' in P else P; fl={a['agent_id']:a['floor'] for a in L}
RR=R['agents'] if 'agents' in R else R['results']
c=collections.Counter((fl[x['agent_id']],x['survived']) for x in RR)
print(tag, R['summary'], {f:f"{c[(f,True)]}/{c[(f,True)]+c[(f,False)]}" for f in sorted({k[0] for k in c})})
