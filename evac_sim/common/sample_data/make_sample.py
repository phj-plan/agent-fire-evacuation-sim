"""
단독 테스트용 더미 데이터 생성기 (표준 v1.0)
실행: 프로젝트 폴더에서  python -m common.sample_data.make_sample

만드는 것: 30 m x 12 m 가상 층 2개(1층, 2층), 실 20개, 200명, 발화 1건
 - scenario.json, space.json, people.json         : 입력용
 - fire_log.json, routes.json, trajectory.json,
   result.json                                    : 각 모듈 출력의 '예시' (단순 계산, 실제 모델 아님)
 - timetable_sample.csv, cafeteria_sample.csv     : task ② 입력 예시
각 모듈은 자기 앞 단계의 샘플 파일을 입력으로 받아 단독 테스트한다.
"""

import csv
import heapq
import math
import random

from common import config
from common.io import save_json
from common.validate import (
    check_scenario,
    check_space,
    check_people,
    check_fire_log,
    check_routes,
    check_trajectory,
    check_result,
    door_exits,
    stair_neighbor_floors,
)

OUT = config.SAMPLE_DIR
V = config.SPEC_VERSION
ROWS, COLS = 24, 60
SID = "SAMPLE"


# ------------------------------------------------------------------ 시나리오
def make_scenario():
    return {
        "version": V,
        "scenario_id": SID,
        "day": "TUE",
        "clock": "10:20",
        "ignition": {"floor": 1, "cell": [5, 42]},
        "fire_growth": "fast",
        "duration_s": config.DURATION_S,
        "reaction_delay_s": 120,
        "exit_strategy": "shortest",
        "fixed_exit_id": None,
        "seed": config.SEED,
    }


# ------------------------------------------------------------------ 공간
def make_floor(has_exit):
    g = [[config.CELL_FLOOR] * COLS for _ in range(ROWS)]
    for i in range(ROWS):
        g[i][0] = g[i][COLS - 1] = config.CELL_WALL
    for j in range(COLS):
        g[0][j] = g[ROWS - 1][j] = g[10][j] = g[13][j] = config.CELL_WALL
    for k in range(1, 5):  # 실 사이 칸막이 벽
        for i in list(range(1, 10)) + list(range(14, 23)):
            g[i][12 * k] = config.CELL_WALL
    for k in range(5):  # 실 출입문
        g[10][6 + 12 * k] = config.CELL_DOOR
        g[13][6 + 12 * k] = config.CELL_DOOR
    for i in (11, 12):  # 계단 A(서쪽), B(동쪽)
        g[i][2] = config.CELL_STAIR
        g[i][57] = config.CELL_STAIR
        if has_exit:  # 1층만 외부 출구
            g[i][0] = config.CELL_EXIT
            g[i][COLS - 1] = config.CELL_EXIT
    return g


def make_space():
    floors, rooms = {}, []
    for f in (1, 2):
        floors[str(f)] = {"rows": ROWS, "cols": COLS, "grid": make_floor(f == 1)}
        for side, (r0, r1, door_row) in enumerate([(1, 9, 10), (14, 22, 13)]):
            for k in range(5):
                c0, c1 = 1 + 12 * k, 11 + 12 * k if k < 4 else 58
                cells = [[i, j] for i in range(r0, r1 + 1) for j in range(c0, c1 + 1)]
                rooms.append(
                    {
                        "room_id": f"{f}{side * 5 + k + 1:02d}",
                        "floor": f,
                        "type": "classroom",
                        "cells": cells,
                        "doors": [[door_row, 6 + 12 * k]],
                    }
                )
    return {
        "version": V,
        "building": "SAMPLE(가상 층)",
        "cell_size_m": config.CELL_SIZE_M,
        "floors": floors,
        "rooms": rooms,
        "exits": [
            {"exit_id": "EXIT_A", "floor": 1, "type": "door", "cells": [[11, 0], [12, 0]]},
            {"exit_id": "EXIT_B", "floor": 1, "type": "door", "cells": [[11, 59], [12, 59]]},
        ],
        "stairs": [
            {"stair_id": "STAIR_A", "cells": {"1": [[11, 2], [12, 2]], "2": [[11, 2], [12, 2]]}},
            {"stair_id": "STAIR_B", "cells": {"1": [[11, 57], [12, 57]], "2": [[11, 57], [12, 57]]}},
        ],
    }


# ------------------------------------------------------------------ 사람
def make_people(space, scenario):
    rnd = random.Random(scenario["seed"])
    agents, n = [], 1
    for rm in space["rooms"]:
        cells = rnd.sample(rm["cells"], 10)
        for k, c in enumerate(cells):
            agents.append(
                {
                    "agent_id": f"P{n:04d}",
                    "role": "professor" if k == 0 else "student",
                    "floor": rm["floor"],
                    "cell": c,
                    "room_id": rm["room_id"],
                    "speed_mps": round(rnd.uniform(1.0, 1.4), 2),
                    "reaction_delay_s": scenario["reaction_delay_s"],
                    "persona": {},
                }
            )
            n += 1
    return {"version": V, "scenario_id": SID, "agents": agents}


def make_csv():
    with open(OUT / "timetable_sample.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["day", "start", "end", "room_id", "course", "students"])
        w.writerow(["TUE", "10:00", "10:50", "101", "의료정보학개론", 35])
        w.writerow(["TUE", "10:00", "10:50", "203", "데이터베이스", 28])
        w.writerow(["TUE", "11:00", "11:50", "101", "프로그래밍기초", 40])
    with open(OUT / "cafeteria_sample.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["day", "start", "end", "diners"])
        w.writerow(["TUE", "11:30", "13:30", 250])


# ------------------------------------------------------------------ 공통: 이웃 셀 (부록 E-5 이동 규칙)
def neighbors(space, node):
    """(floor, i, j)에서 한 번에 갈 수 있는 셀과 이동 거리(m)를 돌려준다.
    계단 이동은 거리 대신 WALK_SPEED_MPS * STAIR_TIME_PER_FLOOR_S (= 기본 속도 기준 환산 거리)."""
    f, i, j = node
    g = space["floors"][str(f)]["grid"]
    out = []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if di == 0 and dj == 0:
                continue
            ni, nj = i + di, j + dj
            if not (0 <= ni < len(g) and 0 <= nj < len(g[0])):
                continue
            if g[ni][nj] not in config.WALKABLE:
                continue
            if di != 0 and dj != 0:  # 대각선: 벽 모서리 통과 금지
                if g[i][nj] not in config.WALKABLE or g[ni][j] not in config.WALKABLE:
                    continue
            out.append(((f, ni, nj), config.CELL_SIZE_M * (math.sqrt(2) if di and dj else 1.0)))
    if g[i][j] == config.CELL_STAIR:  # 계단: 같은 계단의 바로 위·아래 층, 같은 [i, j]
        for st in space["stairs"]:
            if [i, j] in st["cells"].get(str(f), []):
                for nf in stair_neighbor_floors(st, f):
                    if [i, j] in st["cells"][str(nf)]:
                        out.append(((nf, i, j), config.WALK_SPEED_MPS * config.STAIR_TIME_PER_FLOOR_S))
    return out


def dijkstra(space, sources):
    dist, prev, pq = {}, {}, []
    for s in sources:
        dist[s] = 0.0
        heapq.heappush(pq, (0.0, s))
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in neighbors(space, u):
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    return dist, prev


# ------------------------------------------------------------------ 화재 (더미)
def make_fire_log(space, scenario):
    ig = scenario["ignition"]
    src = (ig["floor"], ig["cell"][0], ig["cell"][1])
    dist, _ = dijkstra(space, [src])
    aset = {}
    for fk, fl in space["floors"].items():
        grid = [[None] * fl["cols"] for _ in range(fl["rows"])]
        for i in range(fl["rows"]):
            for j in range(fl["cols"]):
                node = (int(fk), i, j)
                if fk == str(ig["floor"]) and node in dist:  # 더미: 발화층만, 연기 0.3 m/s
                    t = int(160 + dist[node] / 0.3)
                    grid[i][j] = t if t <= scenario["duration_s"] else None
        aset[fk] = grid
    frames = []
    for t in range(0, scenario["duration_s"] + 1, config.LOG_INTERVAL_S):
        flame, smoke = [], []
        for (f, i, j), d in dist.items():
            if f != ig["floor"]:
                continue
            if d <= t / 60.0:
                flame.append([f, i, j])
            s = min(1.0, max(0.0, (t - (60 + d / 0.3)) / 100.0))
            if s >= config.SMOKE_MIN:
                smoke.append([f, i, j, round(s, 2)])
        frames.append({"t": t, "flame": flame, "smoke": smoke})
    return {
        "version": V,
        "scenario_id": SID,
        "ignition": ig,
        "t_detect_s": 52,
        "t_alarm_s": 82,
        "duration_s": scenario["duration_s"],
        "log_interval_s": config.LOG_INTERVAL_S,
        "aset": aset,
        "frames": frames,
    }


# ------------------------------------------------------------------ 경로 (더미: 최단 출구)
def make_routes(space, people):
    exit_of, sources = {}, []
    for ex in door_exits(space).values():  # 완강기(rescue)는 v1.0 경로 탐색에서 제외
        for c in ex["cells"]:
            node = (ex["floor"], c[0], c[1])
            sources.append(node)
            exit_of[node] = ex["exit_id"]
    dist, prev = dijkstra(space, sources)
    routes = {}
    for a in people["agents"]:
        node = (a["floor"], a["cell"][0], a["cell"][1])
        if node not in dist:
            routes[a["agent_id"]] = {"exit_id": None, "path": [list(node)]}
            continue
        path = [node]
        while path[-1] in prev:
            path.append(prev[path[-1]])
        routes[a["agent_id"]] = {"exit_id": exit_of[path[-1]], "path": [list(p) for p in path]}
    return {"version": V, "scenario_id": SID, "routes": routes}


# ------------------------------------------------------------------ 궤적 (더미: 병목 없음)
def make_trajectory(people, routes, fire_log, scenario):
    out = {}
    for a in people["agents"]:
        r = routes["routes"][a["agent_id"]]
        start = fire_log["t_alarm_s"] + a["reaction_delay_s"]
        path = r["path"]
        times = [0.0]  # 경로 각 셀 도착까지 걸리는 시간
        for k in range(1, len(path)):
            p, q = path[k - 1], path[k]
            if p[0] != q[0]:
                step = config.STAIR_TIME_PER_FLOOR_S
            else:
                diag = p[1] != q[1] and p[2] != q[2]
                step = config.CELL_SIZE_M * (math.sqrt(2) if diag else 1.0) / a["speed_mps"]
            times.append(times[-1] + step)
        exit_t = math.ceil(start + times[-1]) if r["exit_id"] else None
        end = exit_t if exit_t is not None and exit_t <= scenario["duration_s"] else scenario["duration_s"]
        if exit_t is not None and exit_t > scenario["duration_s"]:
            exit_t = None
        pos, k = [], 0
        for t in range(0, end + 1, config.DT_S):
            e = t - start
            if e <= 0:
                f, i, j = path[0]
            else:
                while k + 1 < len(times) and times[k + 1] <= e:
                    k += 1
                if k + 1 >= len(times):
                    f, i, j = path[-1]
                else:
                    p, q = path[k], path[k + 1]
                    if p[0] != q[0]:
                        f, i, j = p
                    else:
                        u = (e - times[k]) / (times[k + 1] - times[k])
                        f, i, j = p[0], p[1] + (q[1] - p[1]) * u, p[2] + (q[2] - p[2]) * u
            pos.append([t, f, round(i, 2), round(j, 2)])
        out[a["agent_id"]] = {"start_move_t": start, "exit_t": exit_t, "positions": pos}
    return {"version": V, "scenario_id": SID, "dt_s": config.DT_S, "agents": out}


# ------------------------------------------------------------------ 판정 (규격의 판정 규칙 그대로)
def make_result(routes, trajectory, fire_log, scenario):
    rows, survived, max_rset = [], 0, 0
    for aid, tr in trajectory["agents"].items():
        fail_t, fail_cell = None, None
        for t, f, i, j in tr["positions"]:
            a = fire_log["aset"][str(f)][round(i)][round(j)]
            if a is not None and t >= a:
                fail_t, fail_cell = t, [f, round(i), round(j)]
                break
        if fail_t is None and tr["exit_t"] is None:
            last = tr["positions"][-1]
            fail_t, fail_cell = scenario["duration_s"], [last[1], round(last[2]), round(last[3])]
        ok = fail_t is None
        survived += 1 if ok else 0
        if ok:
            max_rset = max(max_rset, tr["exit_t"])
        rows.append(
            {
                "agent_id": aid,
                "exit_id": routes["routes"][aid]["exit_id"],
                "rset_s": tr["exit_t"],
                "survived": ok,
                "fail_t": fail_t,
                "fail_cell": fail_cell,
            }
        )
    total = len(rows)
    return {
        "version": V,
        "scenario_id": SID,
        "summary": {
            "total": total,
            "survived": survived,
            "survival_rate": round(survived / total, 3),
            "max_rset_s": max_rset,
        },
        "agents": rows,
    }


def main():
    sc = make_scenario()
    sp = make_space()
    check_space(sp)
    check_scenario(sc, sp)
    pp = make_people(sp, sc)
    check_people(pp, sp)
    fl = make_fire_log(sp, sc)
    check_fire_log(fl, sp)
    rt = make_routes(sp, pp)
    check_routes(rt, pp, sp)
    tj = make_trajectory(pp, rt, fl, sc)
    check_trajectory(tj, pp, sc)
    rs = make_result(rt, tj, fl, sc)
    check_result(rs, pp)
    for name, data in [
        ("scenario", sc),
        ("space", sp),
        ("people", pp),
        ("fire_log", fl),
        ("routes", rt),
        ("trajectory", tj),
        ("result", rs),
    ]:
        save_json(data, OUT / f"{name}.json")
    make_csv()
    print("샘플 생성 완료:", OUT)
    print("요약:", rs["summary"])


if __name__ == "__main__":
    main()
