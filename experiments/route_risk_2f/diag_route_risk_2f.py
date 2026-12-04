"""
출구 전략 비교 보조 진단 — 서쪽 실(201·204·205·206) 대표 1명씩, 출구 A·B까지 최단 경로의 ASET 여유를 계산한다.
실행: sim_lab 폴더에서  ../evac_sim/.venv/bin/python diag_route_risk_2f.py
- 입력: results_strategy_2f/compare_strategy_2f.csv의 aset_aware run_id → runs/<ID>/run_info.json(2층 ASET)·space.json·people.json
- 경로: movement 모듈의 그래프·최단거리 함수를 읽기만 해서 사용 (movement 코드 수정 없음)
- 여유(s) = ASET(셀) − (이동 시작 시각 + 그 셀까지 이동 시간). 음수면 그 셀에 도착할 때 이미 위험
- 출력: results_strategy_2f/route_risk_2f.md, fig3_strategy_survival.png(다시 그림)
"""

import csv
import json
import math
import sys
from pathlib import Path

import run_compare_strategy_2f as rc
import sim_server

sys.path.insert(0, str(sim_server.EVAC))
from modules.movement import movement as mv  # noqa: E402  (읽기만 함)

WEST_ROOMS = ["201", "204", "205", "206"]
EXITS = ["EXIT_A", "EXIT_B"]


def read_rows():
    with open(rc.OUT / "compare_strategy_2f.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["survival_rate"] = float(r["survival_rate"])
    return rows


def route_margin(adj, space, start, t0_s, speed_mps, aset2, exit_id):
    """start에서 exit_id까지 최단 경로(거리 기준)를 따라갈 때 최소 여유와 그 지점까지 거리."""
    goals = mv._exit_cells(space, [exit_id])
    dist_m, nxt = mv._field(adj, list(goals), 1.0, 0.0)
    path = mv._follow(start, nxt)
    min_margin_s, at_m = math.inf, 0.0
    for c in path[1:]:
        walked_m = dist_m[start] - dist_m[c]
        a = aset2[c[1]][c[2]]
        if a is None:
            continue
        margin_s = a - (t0_s + walked_m / speed_mps)
        if margin_s < min_margin_s:
            min_margin_s, at_m = margin_s, walked_m
    return dist_m[start], min_margin_s, at_m


def main():
    rows = read_rows()
    rc.draw(rows)
    lines = [
        "# 출구별 경로 위험 진단 (서쪽 실 대표 1명)",
        "",
        "- 생성: `04_개발/sim_lab/diag_route_risk_2f.py` · 입력 run은 compare_strategy_2f.csv의 aset_aware 실행",
        "- 경로: 출구까지 거리 최단 경로(연기 무시). 여유 = ASET − (이동 시작 + 이동 시간). 음수 = 도착 시 이미 위험",
        "- '최소 여유 지점'은 출발점에서 경로를 따라 잰 거리(m)",
        "",
        "| 발화 | 실 | 출구 | 경로 거리(m) | 최소 여유(s) | 최소 여유 지점(m) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        if r["exit_strategy"] != "aset_aware":
            continue
        run_dir = sim_server.RUNS / r["run_id"]
        info = json.loads((run_dir / "run_info.json").read_text(encoding="utf-8"))
        space = json.loads((run_dir / "space.json").read_text(encoding="utf-8"))
        people = json.loads((run_dir / "people.json").read_text(encoding="utf-8"))
        adj = mv._build_graph(space)
        done = set()
        for a in people["agents"]:
            room = a["room_id"]
            if room not in WEST_ROOMS or room in done:
                continue
            done.add(room)
            start = (a["floor"], a["cell"][0], a["cell"][1])
            t0_s = info["t_alarm_s"] + a["reaction_delay_s"]
            for ex in EXITS:
                d_m, m_s, at_m = route_margin(adj, space, start, t0_s, a["speed_mps"], info["aset"], ex)
                lines.append(f"| {r['ignition']} | {room} | {ex} | {d_m:.1f} | {m_s:.0f} | {at_m:.1f} |")
    (rc.OUT / "route_risk_2f.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("완료:", rc.OUT / "route_risk_2f.md")


if __name__ == "__main__":
    main()
