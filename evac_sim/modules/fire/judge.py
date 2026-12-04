"""
task ⑤ 재난 확산·판정 (판정) — 표준 v1.0
함수 이름·인자·반환 형식은 바꾸지 않는다. (변경은 부록 K 절차)
내부 구현(보조 함수 추가 등)은 자유.

판정 기준: RSET < ASET (보고서 4.2) — 사람이 지나는 셀마다 '그 셀이 위험해지는 시각(aset)'과
           '그 사람이 그 셀에 있는 시각(t)'을 비교한다. 출구까지 한 번도 t ≥ aset이 아니면 생존.
"""

from common import config
from common.validate import check_result


def _aset_at(aset, floor, i, j):
    """셀 (floor, i, j)의 aset(s)을 돌려준다. 그 층이 없거나 격자 밖이면 None(끝까지 안전)."""
    grid = aset.get(str(floor))
    if grid is None:
        return None
    if i < 0 or i >= len(grid) or j < 0 or j >= len(grid[i]):
        return None
    return grid[i][j]


def _judge_one(positions, exit_t, aset, duration_s):
    """한 사람 판정. (survived, fail_t, fail_cell)을 돌려준다. 부록 E-7 규칙 1~4 순서 그대로."""
    # 규칙 1·2: t 순서로 보며 처음 t ≥ a가 되는 위치에서 미생존
    for t, f, i, j in sorted(positions, key=lambda p: p[0]):
        cell = [f, round(i), round(j)]
        a = _aset_at(aset, cell[0], cell[1], cell[2])
        if a is not None and t >= a:
            return False, t, cell
    # 규칙 3: 위반은 없지만 끝까지 탈출하지 못함
    if exit_t is None:
        last = max(positions, key=lambda p: p[0])
        return False, duration_s, [last[1], round(last[2]), round(last[3])]
    # 규칙 4: 생존
    return True, None, None


def judge(space, routes, trajectory, fire_log, scenario):
    """사람마다 생존 여부를 판정한다.

    입력
      space, routes, trajectory, fire_log, scenario : 각 부록 E 규격 dict (수정하지 않음)
    반환
      result dict — 부록 E-7 규격
    판정 규칙 (부록 E-7, 이 순서 그대로)
      1. positions를 t 순서로 보며 셀 (f, round(i), round(j))의 aset 값 a를 찾는다
      2. a가 null이 아니고 t >= a 이면 미생존: fail_t = t, fail_cell = 그 셀, 확인 중단
      3. 끝까지 위반이 없는데 exit_t가 null이면 미생존: fail_t = duration_s, fail_cell = 마지막 위치 셀
      4. 그 외는 생존. rset_s는 생존·미생존 모두 trajectory의 exit_t 값
    """
    aset = fire_log["aset"]
    duration_s = scenario["duration_s"]

    agents = []
    for agent_id, tr in trajectory["agents"].items():
        survived, fail_t, fail_cell = _judge_one(tr["positions"], tr["exit_t"], aset, duration_s)
        agents.append({
            "agent_id": agent_id,
            "exit_id": routes["routes"][agent_id]["exit_id"],
            "rset_s": tr["exit_t"],
            "survived": survived,
            "fail_t": fail_t,
            "fail_cell": fail_cell,
        })

    total = len(agents)
    survived_n = sum(1 for a in agents if a["survived"])
    rset_ok = [a["rset_s"] for a in agents if a["survived"]]
    result = {
        "version": config.SPEC_VERSION,
        "scenario_id": scenario["scenario_id"],
        "summary": {
            "total": total,
            "survived": survived_n,
            "survival_rate": round(survived_n / total, 3) if total else 0.0,
            "max_rset_s": max(rset_ok) if rset_ok else 0,  # 생존자 exit_t 최댓값, 없으면 0 (E-7)
        },
        "agents": agents,
    }
    check_result(result)
    return result
