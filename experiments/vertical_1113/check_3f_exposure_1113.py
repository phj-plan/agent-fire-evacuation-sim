"""
3층 ASET이 생기는 시점에 3층 재실자가 어디 있는지 확인 (읽기만).
실행: sim_lab 폴더에서  ../evac_sim/.venv/bin/python check_3f_exposure_1113.py
입력: evac_sim/output/vertical_1113/{206,201,corr}/ 의 people.json · trajectory.json · fire_log.json · result.json
출력: evac_sim/output/vertical_1113/check_3f_exposure.txt
"""

import json
from pathlib import Path

RES = Path(__file__).resolve().parent.parent / "evac_sim" / "output" / "vertical_1113"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def floor_at(positions, t):
    """t초의 층 (그 전에 탈출했으면 None)"""
    for p in positions:
        if p[0] == t:
            return p[1]
    return None


lines = ["3층 ASET 노출 점검 (2026-11-13) — 조건: 941명, 지연 120 s, shortest, seed 42, fire v0.4", ""]
for key, name in [("206", "206호 [54, 32]"), ("201", "201호 [21, 57]"), ("corr", "계단 앞 복도 [28, 57]")]:
    d = RES / key
    pe, tj, fl, rs = (read_json(d / n) for n in ["people.json", "trajectory.json", "fire_log.json", "result.json"])
    a3 = fl["aset"]["3"]
    vals = [v for row in a3 for v in row if v is not None]
    start = {a["agent_id"]: a["floor"] for a in pe["agents"]}
    ids3 = [aid for aid, f in start.items() if f == 3]
    dead = [a for a in rs["agents"] if not a["survived"]]
    dead3_cell = sum(1 for a in dead if a["fail_cell"][0] == 3)
    dead_from3 = sum(1 for a in dead if start[a["agent_id"]] == 3)
    lines.append(f"[{name}]")
    lines.append(f"  미생존 {len(dead)}명 — 3층 출발자 {dead_from3}명, 판정 칸이 3층인 사람 {dead3_cell}명")
    if not vals:
        lines.append("  3층 ASET 칸 0 → 노출 없음")
        lines.append("")
        continue
    amin = min(vals)
    on3 = sum(1 for aid in ids3 if floor_at(tj["agents"][aid]["positions"], amin) == 3)
    passed, margins = 0, []
    for aid, a in tj["agents"].items():
        for t, f, i, j in a["positions"]:
            if f == 3 and a3[round(i)][round(j)] is not None:
                passed += 1
                margins.append(a3[round(i)][round(j)] - t)
                break
    lines.append(f"  3층 ASET {len(vals)}칸, 최소 {amin} s")
    lines.append(f"  {amin} s 시점에 3층에 남아 있는 3층 출발자: {on3}/{len(ids3)}명")
    lines.append(f"  3층 ASET 칸을 지나간 사람 {passed}명 — 처음 지날 때 그 칸 ASET까지 남은 시간 최소 {min(margins)} s")
    lines.append("")

out = RES / "check_3f_exposure.txt"
out.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
print("저장:", out)
