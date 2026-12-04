"""
데이터 규격 검사기 — 개발 환경 및 협업 표준 v1.0 부록 E 기준
각 모듈은 결과를 반환하기 직전에 해당 check_* 함수를 통과해야 한다.
문제가 있으면 ValueError를 발생시키고, 발견한 문제를 한 번에 보여준다(최대 30건).
인자 space / people / scenario를 함께 주면 모듈 사이의 연결 규칙까지 검사한다.
"""

import math

from common import config

DAYS = ["MON", "TUE", "WED", "THU", "FRI"]
ROLES = ["student", "professor", "assistant", "diner", "staff"]
ROOM_TYPES = ["classroom", "lab", "office", "cafeteria", "restroom", "etc"]
STRATEGIES = ["shortest", "aset_aware", "fixed"]
GROWTHS = ["slow", "medium", "fast", "ultrafast"]


# ------------------------------------------------------------------ 공통 도구
def _need(d, keys, where, errs):
    for k in keys:
        if k not in d:
            errs.append(f"{where}: '{k}' 필드 없음")


def _is_cell(c):
    return isinstance(c, list) and len(c) == 2 and all(isinstance(v, int) for v in c)


def _is_fcell(c):
    return isinstance(c, list) and len(c) == 3 and all(isinstance(v, int) for v in c)


def _raise(name, errs):
    if errs:
        msg = f"[{name}] 규격 오류 {len(errs)}건\n - " + "\n - ".join(errs[:30])
        raise ValueError(msg)


def _version(d, where, errs):
    if d.get("version") != config.SPEC_VERSION:
        errs.append(f"{where}: version은 '{config.SPEC_VERSION}'이어야 함 (현재 {d.get('version')})")


def _cell_value(space, f, i, j):
    """space 격자의 셀 코드. 범위 밖이거나 없는 층이면 None."""
    fl = space["floors"].get(str(f))
    if fl is None or not (0 <= i < fl["rows"] and 0 <= j < fl["cols"]):
        return None
    return fl["grid"][i][j]


def _walkable(space, f, i, j):
    return _cell_value(space, f, i, j) in config.WALKABLE


def _same_ids(people, ids, where, errs):
    """people의 agent_id 목록과 정확히 같은지 확인 (빠진 사람도, 없는 사람도 안 됨)."""
    want = set(a["agent_id"] for a in people["agents"])
    got = set(ids)
    if want - got:
        errs.append(f"{where}: people에 있는데 빠진 agent {len(want - got)}명 (예: {sorted(want - got)[:3]})")
    if got - want:
        errs.append(f"{where}: people에 없는 agent {len(got - want)}명 (예: {sorted(got - want)[:3]})")


def door_exits(space):
    """경로 탐색에 쓰는 출구 = type이 'door'인 출구 (완강기 'rescue'는 v1.0에서 제외)."""
    return {ex["exit_id"]: ex for ex in space["exits"] if ex["type"] == "door"}


def stair_neighbor_floors(stair, f):
    """계단이 연결하는 층 중 f 바로 위·아래 층 (config.FLOORS 순서 기준)."""
    floors = sorted((int(k) for k in stair["cells"]), key=config.FLOORS.index)
    k = floors.index(f)
    return [floors[x] for x in (k - 1, k + 1) if 0 <= x < len(floors)]


def is_step(space, p, q):
    """p → q가 한 번의 이동으로 허용되는지 (부록 E-5 이동 규칙)."""
    if p[0] == q[0]:
        di, dj = q[1] - p[1], q[2] - p[2]
        if max(abs(di), abs(dj)) != 1 or not _walkable(space, *q):
            return False
        if di != 0 and dj != 0:  # 대각선은 양옆 두 셀이 모두 이동 가능해야 함
            return _walkable(space, p[0], p[1], q[2]) and _walkable(space, p[0], q[1], p[2])
        return True
    if (p[1], p[2]) != (q[1], q[2]):
        return False
    for st in space["stairs"]:
        cells = st["cells"]
        if [p[1], p[2]] in cells.get(str(p[0]), []) and [q[1], q[2]] in cells.get(str(q[0]), []):
            if q[0] in stair_neighbor_floors(st, p[0]):
                return True
    return False


# ------------------------------------------------------------------ E-1
def check_scenario(s, space=None):
    errs = []
    keys = [
        "version",
        "scenario_id",
        "day",
        "clock",
        "ignition",
        "fire_growth",
        "duration_s",
        "reaction_delay_s",
        "exit_strategy",
        "fixed_exit_id",
        "seed",
    ]
    _need(s, keys, "scenario", errs)
    _raise("scenario", errs)
    _version(s, "scenario", errs)
    if s["day"] not in DAYS:
        errs.append(f"scenario.day는 {DAYS} 중 하나")
    if not (isinstance(s["clock"], str) and len(s["clock"]) == 5 and s["clock"][2] == ":"):
        errs.append("scenario.clock은 'HH:MM' 문자열")
    ig = s["ignition"]
    if not (isinstance(ig.get("floor"), int) and _is_cell(ig.get("cell"))):
        errs.append("scenario.ignition은 {'floor': int, 'cell': [i, j]}")
    if s["fire_growth"] not in GROWTHS:
        errs.append(f"scenario.fire_growth는 {GROWTHS} 중 하나")
    for k in ["duration_s", "reaction_delay_s", "seed"]:
        if not isinstance(s[k], int):
            errs.append(f"scenario.{k}는 정수")
    if s["exit_strategy"] not in STRATEGIES:
        errs.append(f"scenario.exit_strategy는 {STRATEGIES} 중 하나")
    if s["exit_strategy"] == "fixed" and not s["fixed_exit_id"]:
        errs.append("exit_strategy가 'fixed'이면 fixed_exit_id 필요")
    if space is not None:
        if _is_cell(ig.get("cell")) and not _walkable(space, ig["floor"], *ig["cell"]):
            errs.append("scenario.ignition.cell이 이동 가능한 셀이 아님")
        if s["fixed_exit_id"] and s["fixed_exit_id"] not in door_exits(space):
            errs.append(f"fixed_exit_id '{s['fixed_exit_id']}'가 space의 door 출구에 없음")
    _raise("scenario", errs)


# ------------------------------------------------------------------ E-2
def check_space(sp):
    errs = []
    _need(sp, ["version", "building", "cell_size_m", "floors", "rooms", "exits", "stairs"], "space", errs)
    _raise("space", errs)
    _version(sp, "space", errs)
    if sp["cell_size_m"] != config.CELL_SIZE_M:
        errs.append(f"space.cell_size_m은 {config.CELL_SIZE_M}")
    for fk, fl in sp["floors"].items():
        if not isinstance(fk, str) or int(fk) not in config.FLOORS:
            errs.append(f"space.floors 키 '{fk}'는 {config.FLOORS} 중 하나의 문자열")
            continue
        _need(fl, ["rows", "cols", "grid"], f"space.floors['{fk}']", errs)
        if "grid" not in fl:
            continue
        if len(fl["grid"]) != fl["rows"]:
            errs.append(f"floors['{fk}'].grid 행 수가 rows와 다름")
        for r, row in enumerate(fl["grid"]):
            if len(row) != fl["cols"]:
                errs.append(f"floors['{fk}'].grid[{r}] 열 수가 cols와 다름")
                break
            bad = [v for v in row if v not in (0, 1, 2, 3, 4, 5)]
            if bad:
                errs.append(f"floors['{fk}'].grid[{r}]에 허용되지 않은 값 {bad[0]}")
    _raise("space", errs)

    for rm in sp["rooms"]:
        _need(rm, ["room_id", "floor", "type", "cells", "doors"], f"room {rm.get('room_id')}", errs)
        if not isinstance(rm.get("room_id"), str):
            errs.append("room_id는 문자열")
        if rm.get("type") not in ROOM_TYPES:
            errs.append(f"room {rm.get('room_id')}.type은 {ROOM_TYPES} 중 하나")
        for c in rm.get("doors", []):
            if _cell_value(sp, rm["floor"], *c) != config.CELL_DOOR:
                errs.append(f"room {rm.get('room_id')}.doors {c}의 grid 값이 5(문)가 아님")
    ids = set()
    for ex in sp["exits"]:
        _need(ex, ["exit_id", "floor", "type", "cells"], f"exit {ex.get('exit_id')}", errs)
        if ex.get("exit_id") in ids:
            errs.append(f"exit_id '{ex.get('exit_id')}' 중복")
        ids.add(ex.get("exit_id"))
        want = {"door": config.CELL_EXIT, "rescue": config.CELL_RESCUE}.get(ex.get("type"))
        if want is None:
            errs.append(f"exit {ex.get('exit_id')}.type은 'door' 또는 'rescue'")
            continue
        for c in ex.get("cells", []):
            if _cell_value(sp, ex["floor"], *c) != want:
                errs.append(f"exit {ex['exit_id']}.cells {c}의 grid 값이 {want}가 아님")
    if not door_exits(sp):
        errs.append("type이 'door'인 출구가 하나 이상 필요")
    for st in sp["stairs"]:
        _need(st, ["stair_id", "cells"], f"stair {st.get('stair_id')}", errs)
        if not isinstance(st.get("cells"), dict) or len(st["cells"]) < 2:
            errs.append(f"stair {st.get('stair_id')}는 2개 층 이상 연결해야 함")
            continue
        for fk, cells in st["cells"].items():
            for c in cells:
                if _cell_value(sp, int(fk), *c) != config.CELL_STAIR:
                    errs.append(f"stair {st['stair_id']} {fk}층 {c}의 grid 값이 3(계단)이 아님")
    _raise("space", errs)


# ------------------------------------------------------------------ E-3
def check_people(pp, space=None):
    errs = []
    _need(pp, ["version", "scenario_id", "agents"], "people", errs)
    _raise("people", errs)
    _version(pp, "people", errs)
    used = set()
    for n, a in enumerate(pp["agents"], start=1):
        aid = a.get("agent_id")
        keys = ["agent_id", "role", "floor", "cell", "room_id", "speed_mps", "reaction_delay_s", "persona"]
        _need(a, keys, f"agent {aid}", errs)
        if aid != f"P{n:04d}":
            errs.append(f"agent_id는 P0001부터 빈 번호 없이 순서대로 (위치 {n}: {aid})")
        if a.get("role") not in ROLES:
            errs.append(f"agent {aid}.role은 {ROLES} 중 하나")
        if not _is_cell(a.get("cell")):
            errs.append(f"agent {aid}.cell은 [i, j] 정수")
        elif space is not None and _cell_value(space, a.get("floor"), *a["cell"]) != config.CELL_FLOOR:
            errs.append(f"agent {aid}의 위치가 바닥 셀(grid 0)이 아님")
        elif (a.get("floor"), *a["cell"]) in used:
            errs.append(f"agent {aid}: 같은 셀에 두 명 이상 배치됨 (한 셀에 한 명)")
        else:
            used.add((a.get("floor"), *a["cell"]))
        if not (isinstance(a.get("speed_mps"), (int, float)) and a.get("speed_mps", 0) > 0):
            errs.append(f"agent {aid}.speed_mps는 0보다 큰 수")
        if not isinstance(a.get("reaction_delay_s"), int):
            errs.append(f"agent {aid}.reaction_delay_s는 정수")
    _raise("people", errs)


# ------------------------------------------------------------------ E-4
def check_fire_log(fl, space=None):
    errs = []
    keys = [
        "version",
        "scenario_id",
        "ignition",
        "t_detect_s",
        "t_alarm_s",
        "duration_s",
        "log_interval_s",
        "aset",
        "frames",
    ]
    _need(fl, keys, "fire_log", errs)
    _raise("fire_log", errs)
    _version(fl, "fire_log", errs)
    if fl["t_alarm_s"] < fl["t_detect_s"]:
        errs.append("t_alarm_s는 t_detect_s 이상")
    if fl["log_interval_s"] != config.LOG_INTERVAL_S:
        errs.append(f"log_interval_s는 {config.LOG_INTERVAL_S}")
    for fk, grid in fl["aset"].items():
        if space is not None:
            sf = space["floors"].get(fk)
            if sf is None or len(grid) != sf["rows"] or any(len(r) != sf["cols"] for r in grid):
                errs.append(f"aset['{fk}'] 크기가 space 격자와 다름")
        if any(not (v is None or isinstance(v, int)) for row in grid for v in row):
            errs.append(f"aset['{fk}'] 값은 정수(s) 또는 null")
    if space is not None and set(fl["aset"]) != set(space["floors"]):
        errs.append("aset의 층 키가 space.floors와 다름")
    want_t = list(range(0, fl["duration_s"] + 1, fl["log_interval_s"]))
    if [fr.get("t") for fr in fl["frames"]] != want_t:
        errs.append("frames의 t는 0부터 log_interval_s 간격으로 duration_s까지 빠짐없이")
    for fr in fl["frames"]:
        _need(fr, ["t", "flame", "smoke"], "fire_log.frame", errs)
        if not all(_is_fcell(c) for c in fr.get("flame", [])):
            errs.append(f"t={fr.get('t')}: flame 항목은 [floor, i, j]")
        for c in fr.get("smoke", []):
            if not (isinstance(c, list) and len(c) == 4 and config.SMOKE_MIN <= c[3] <= 1):
                errs.append(f"t={fr.get('t')}: smoke 항목은 [floor, i, j, 농도({config.SMOKE_MIN}~1)]")
                break
    _raise("fire_log", errs)


# ------------------------------------------------------------------ E-5
def check_routes(rt, people=None, space=None):
    errs = []
    _need(rt, ["version", "scenario_id", "routes"], "routes", errs)
    _raise("routes", errs)
    _version(rt, "routes", errs)
    start = {}
    if people is not None:
        _same_ids(people, rt["routes"].keys(), "routes", errs)
        start = {a["agent_id"]: [a["floor"]] + a["cell"] for a in people["agents"]}
    exits = door_exits(space) if space is not None else {}
    for aid, r in rt["routes"].items():
        _need(r, ["exit_id", "path"], f"route {aid}", errs)
        path = r.get("path", [])
        if len(path) == 0 or not all(_is_fcell(c) for c in path):
            errs.append(f"route {aid}.path는 [floor, i, j] 목록이며 비어 있으면 안 됨")
            continue
        if aid in start and path[0] != start[aid]:
            errs.append(f"route {aid}.path[0]이 people의 시작 위치와 다름")
        if r.get("exit_id") is None:
            if len(path) != 1:
                errs.append(f"route {aid}: exit_id가 null이면 path는 [시작 셀] 하나")
            continue
        if space is None:
            continue
        ex = exits.get(r["exit_id"])
        if ex is None:
            errs.append(f"route {aid}.exit_id '{r['exit_id']}'가 space의 door 출구에 없음")
        elif path[-1][0] != ex["floor"] or path[-1][1:] not in ex["cells"]:
            errs.append(f"route {aid}: 마지막 셀이 {r['exit_id']}의 출구 셀이 아님")
        for k in range(1, len(path)):
            if not is_step(space, path[k - 1], path[k]):
                errs.append(
                    f"route {aid}: {path[k - 1]} → {path[k]} 이동이 규칙(8방향·벽 모서리·계단)에 어긋남"
                )
                break
    _raise("routes", errs)


# ------------------------------------------------------------------ E-6
def check_trajectory(tj, people=None, scenario=None):
    errs = []
    _need(tj, ["version", "scenario_id", "dt_s", "agents"], "trajectory", errs)
    _raise("trajectory", errs)
    _version(tj, "trajectory", errs)
    if tj["dt_s"] != config.DT_S:
        errs.append(f"trajectory.dt_s는 {config.DT_S}")
    start = {}
    if people is not None:
        _same_ids(people, tj["agents"].keys(), "trajectory", errs)
        start = {a["agent_id"]: [a["floor"]] + a["cell"] for a in people["agents"]}
    dur = scenario["duration_s"] if scenario is not None else None
    for aid, a in tj["agents"].items():
        _need(a, ["start_move_t", "exit_t", "positions"], f"trajectory {aid}", errs)
        pos = a.get("positions", [])
        if not pos or any(len(p) != 4 for p in pos):
            errs.append(f"trajectory {aid}.positions 항목은 [t, floor, i, j]")
            continue
        if [p[0] for p in pos] != list(range(0, pos[-1][0] + 1, tj["dt_s"])):
            errs.append(f"trajectory {aid}.positions의 t는 0부터 dt_s 간격으로 빠짐없이")
        if aid in start and [pos[0][1], round(pos[0][2]), round(pos[0][3])] != start[aid]:
            errs.append(f"trajectory {aid}: t=0 위치가 people의 시작 위치와 다름")
        end = a.get("exit_t") if a.get("exit_t") is not None else dur
        if end is not None and pos[-1][0] != end:
            errs.append(f"trajectory {aid}: 마지막 t는 exit_t(없으면 duration_s)와 같아야 함")
        if dur is not None and a.get("exit_t") is not None and a["exit_t"] > dur:
            errs.append(f"trajectory {aid}: exit_t가 duration_s보다 크면 null")
    _raise("trajectory", errs)


# ------------------------------------------------------------------ E-7
def check_result(rs, people=None):
    errs = []
    _need(rs, ["version", "scenario_id", "summary", "agents"], "result", errs)
    _raise("result", errs)
    _version(rs, "result", errs)
    _need(rs["summary"], ["total", "survived", "survival_rate", "max_rset_s"], "result.summary", errs)
    n_ok = 0
    for a in rs["agents"]:
        keys = ["agent_id", "exit_id", "rset_s", "survived", "fail_t", "fail_cell"]
        _need(a, keys, f"result {a.get('agent_id')}", errs)
        if a.get("survived") is True:
            n_ok += 1
            if a.get("fail_t") is not None or a.get("fail_cell") is not None:
                errs.append(f"result {a.get('agent_id')}: 생존이면 fail_t, fail_cell은 null")
        elif a.get("survived") is False:
            if a.get("fail_t") is None or not _is_fcell(a.get("fail_cell")):
                errs.append(f"result {a.get('agent_id')}: 미생존이면 fail_t와 fail_cell [f, i, j] 필요")
        else:
            errs.append(f"result {a.get('agent_id')}.survived는 true/false")
    sm = rs["summary"]
    if sm.get("total") != len(rs["agents"]) or sm.get("survived") != n_ok:
        errs.append("summary.total / survived가 agents 목록과 맞지 않음")
    elif sm["total"] and not math.isclose(sm.get("survival_rate", -1), round(n_ok / sm["total"], 3)):
        errs.append("summary.survival_rate = round(survived / total, 3)")
    if people is not None:
        _same_ids(people, [a.get("agent_id") for a in rs["agents"]], "result", errs)
    _raise("result", errs)
