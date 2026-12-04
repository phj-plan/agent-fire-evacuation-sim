"""통합환경_1204에서 시나리오 하나를 실행하고 결과를 output/smoke_v05_1204/<tag>/에 복사 (fire.py는 그대로 사용)
사용: python run_case.py <evac_sim 경로> <tag> '<시나리오 변경 JSON>'"""
import sys, json, shutil, collections
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(ROOT))
tag, patch = sys.argv[2], json.loads(sys.argv[3])
import main
sc = json.load(open(ROOT / "data/scenario.json", encoding="utf-8")); sc.update(patch)
out = ROOT / "output/smoke_v05_1204" / tag; out.mkdir(parents=True, exist_ok=True)
json.dump(sc, open(out / "scenario.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
main.main(str(out / "scenario.json"))
for n in ("result.json", "people.json", "fire_log.json", "sim_log.json"):
    shutil.copy(ROOT / "output" / n, out / n)
P = json.load(open(out / "people.json")); R = json.load(open(out / "result.json")); FL = json.load(open(out / "fire_log.json"))
L = P["agents"] if "agents" in P else P; fl = {a["agent_id"]: a["floor"] for a in L}
RR = R["agents"] if "agents" in R else R["results"]
c = collections.Counter((fl[x["agent_id"]], x["survived"]) for x in RR)
cue = collections.Counter(a["persona"].get("notice", {}).get("cue") for a in L)
aset = {k: sum(v is not None for r in g for v in r) for k, g in FL["aset"].items()}
fr = FL["frames"][-1]; sm = collections.Counter(s[0] for s in fr["smoke"])
summ = {"tag": tag, "summary": R["summary"], "by_floor": {f: f"{c[(f, True)]}/{c[(f, True)] + c[(f, False)]}" for f in sorted({k[0] for k in c})},
        "aset_cells": aset, "smoke_cells_last_frame": dict(sm), "notice_cue": dict(cue)}
json.dump(summ, open(out / "summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False))
