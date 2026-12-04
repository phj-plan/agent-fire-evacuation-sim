import sys, json, itertools, time
from pathlib import Path
ROOT = Path(sys.argv[1]); sys.path.insert(0, str(ROOT))
from common import config
from modules.space.space import build_space
import modules.fire.fire as F
import numpy as np
space = build_space(config.DATA_DIR)
base = json.load(open(ROOT/'data/scenario.json'))
IGN = {'206호': (2,[54,32]), '계단앞복도': (2,[28,57])}
combos = [('v0.4', 0.3, False, 0.3, 8.0)]
for v in (0.5, 0.75, 1.0):
    for lam in (8.0, 12.0, 20.0):
        combos.append((f'v{v} λ{lam:g}', v, True, 0.3, lam))
combos.append(('v0.5 λ8 down=v', 0.5, True, 0.5, 8.0))
def free(f): 
    g = np.array(space['floors'][str(f)]['grid']); return g != config.CELL_WALL
rows=[]
for name,(fl,cell) in IGN.items():
    sc = dict(base); sc['ignition']={'floor':fl,'cell':cell}
    for tag,v,down,vd,lam in combos:
        F.V_SMOKE_MPS, F.DOWNWARD_ON, F.V_SMOKE_DOWN_MPS, F.LAMBDA_M = v, down, vd, lam
        log = F.simulate_fire(space, sc)
        out = {'ign':name,'tag':tag}
        for t in (300,900):
            fr = next(x for x in log['frames'] if x['t']==t)
            cnt={}
            for f,i,j,_ in fr['smoke']: cnt[f]=cnt.get(f,0)+1
            out[f'smoke{t}'] = {f: round(100*cnt.get(f,0)/free(f).sum(),1) for f in config.FLOORS if str(f) in space['floors']}
        a={}
        for k,g in log['aset'].items():
            vals=[x for r in g for x in r if x is not None]
            a[int(k)] = (len(vals), min(vals) if vals else None)
        out['aset']=a; out['detect']=log['t_detect_s']
        rows.append(out); print(json.dumps(out,ensure_ascii=False), flush=True)
json.dump(rows, open(sys.argv[2],'w'), ensure_ascii=False, indent=1)
