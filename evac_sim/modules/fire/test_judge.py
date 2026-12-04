"""
task ⑤ 판정 단독 테스트 — 실행: evac_sim 폴더에서  python -m modules.fire.test_judge
아래 기존 줄은 지우거나 바꾸지 않는다. 검사를 더 추가하는 것은 허용.
"""

from common import config
from common.io import load_json
from common.validate import check_result
from modules.fire.judge import judge

SAMPLE = config.SAMPLE_DIR


def main():
    space = load_json(SAMPLE / "space.json")
    people = load_json(SAMPLE / "people.json")
    routes = load_json(SAMPLE / "routes.json")
    trajectory = load_json(SAMPLE / "trajectory.json")
    fire_log = load_json(SAMPLE / "fire_log.json")
    scenario = load_json(SAMPLE / "scenario.json")
    out = judge(space, routes, trajectory, fire_log, scenario)
    check_result(out, people)
    expected = load_json(SAMPLE / "result.json")["summary"]
    print("통과: result 규격 OK")
    print("내 결과:", out["summary"])
    print("샘플 기준:", expected, "(판정 규칙대로 구현했으면 같아야 함)")


def extra_checks():
    """v0.3 추가 검사: 사람별 일치, 입력 불변, 규칙 2·3 직접 확인"""
    import copy
    space = load_json(SAMPLE / "space.json")
    routes = load_json(SAMPLE / "routes.json")
    trajectory = load_json(SAMPLE / "trajectory.json")
    fire_log = load_json(SAMPLE / "fire_log.json")
    scenario = load_json(SAMPLE / "scenario.json")
    before = copy.deepcopy([space, routes, trajectory, fire_log, scenario])
    out = judge(space, routes, trajectory, fire_log, scenario)
    assert [space, routes, trajectory, fire_log, scenario] == before, "입력 dict가 바뀜"
    assert out["agents"] == load_json(SAMPLE / "result.json")["agents"], "사람별 결과가 샘플과 다름"

    # 규칙 2: aset 10 s인 셀에 t=12에 있으면 미생존 (fail_t 12)
    fl = {"aset": {"1": [[None, 10]]}}
    tr = {"agents": {"A": {"exit_t": 20, "positions": [[11, 1, 0, 0], [12, 1, 0, 1], [20, 1, 0, 0]]}}}
    rt = {"routes": {"A": {"exit_id": "EXIT_A"}}}
    sc = {"scenario_id": "T", "duration_s": 900}
    a = judge({}, rt, tr, fl, sc)["agents"][0]
    assert (a["survived"], a["fail_t"], a["fail_cell"]) == (False, 12, [1, 0, 1]), a
    # 규칙 3: 위험 셀은 없지만 exit_t null → fail_t = duration_s, 마지막 위치
    tr["agents"]["A"] = {"exit_t": None, "positions": [[0, 1, 0, 0], [5, 1, 0, 0]]}
    a = judge({}, rt, tr, fl, sc)["agents"][0]
    assert (a["survived"], a["fail_t"], a["fail_cell"], a["rset_s"]) == (False, 900, [1, 0, 0], None), a
    # 규칙 4: aset 없는 층(null)만 지나 탈출 → 생존
    tr["agents"]["A"] = {"exit_t": 30, "positions": [[0, 2, 0, 1], [30, 2, 0, 1]]}
    a = judge({}, rt, tr, fl, sc)["agents"][0]
    assert a["survived"] is True and a["fail_t"] is None, a
    print("통과: 사람별 결과 샘플과 일치 · 입력 불변 · 규칙 2·3·4 확인")


if __name__ == "__main__":
    main()
    extra_checks()
