"""
task ⑤ 단독 테스트 — 실행: evac_sim 폴더에서  python -m modules.fire.test_fire
샘플 데이터(common/sample_data)만으로 실행되어야 한다.
아래 기존 줄은 지우거나 바꾸지 않는다. 검사를 더 추가하는 것은 허용.
"""

from common import config
from common.io import load_json, save_json
from common.validate import check_fire_log
from modules.fire.fire import simulate_fire

SAMPLE = config.SAMPLE_DIR


def main():
    space = load_json(SAMPLE / "space.json")
    scenario = load_json(SAMPLE / "scenario.json")
    out = simulate_fire(space, scenario)
    check_fire_log(out, space)
    save_json(out, config.OUTPUT_DIR / "test_fire_log.json")
    print("통과: fire_log 규격 OK")
    extra_checks(space, scenario, out)


# ---------------- 추가 검사 (task ⑤) ----------------
def extra_checks(space, scenario, out):
    import copy

    # 1. 같은 입력이면 같은 결과, 입력 dict는 바뀌지 않음
    before = copy.deepcopy(scenario)
    again = simulate_fire(space, scenario)
    assert again == out, "같은 입력인데 결과가 다름"
    assert scenario == before, "입력 scenario가 바뀜"
    print("통과: 재현성·입력 불변")

    # 2. 점 불씨(radius_m 없음): 감지·경보 시각이 보고서 4.3 값(52 s, 82 s)과 같음
    assert (out["t_detect_s"], out["t_alarm_s"]) == (52, 82), (out["t_detect_s"], out["t_alarm_s"])
    print("통과: 감지 52 s · 경보 82 s (보고서 4.3과 같음)")

    # 3. radius_m = 1.0: 처음부터 불이 타고 있으므로 t=0에 화염이 있고 즉시 감지
    sc = copy.deepcopy(scenario)
    sc["ignition"]["radius_m"] = 1.0
    big = simulate_fire(space, sc)
    assert big["frames"][0]["flame"], "radius_m=1.0인데 t=0에 화염 없음"
    assert big["t_detect_s"] == 0, big["t_detect_s"]
    assert big["ignition"]["radius_m"] == 1.0, "ignition이 그대로 복사되지 않음"
    print("통과: radius_m 1.0 → t=0 화염, 감지 0 s")

    # 4. 지원하지 않는 값은 ValueError
    for key, val in [("fire_growth", "extreme"), ("radius_m", 2.0)]:  # v0.6: slow 지원으로 미지원 예시를 extreme으로 교체
        sc = copy.deepcopy(scenario)
        if key == "radius_m":
            sc["ignition"]["radius_m"] = val
        else:
            sc[key] = val
        try:
            simulate_fire(space, sc)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{key}={val}인데 오류가 나지 않음")
    print("통과: 지원하지 않는 fire_growth·radius_m 거부")

    vertical_checks(space, scenario, out)
    growth_checks(space, scenario, out)


# ---------------- 추가 검사 (v0.4 층간 연기 전파 · v0.5 아래층 전파) ----------------
def _cells(fl, floor):
    """그 층 aset 중 null이 아닌 값 목록"""
    return [v for row in fl["aset"][str(floor)] for v in row if v is not None]


def vertical_checks(space, scenario, out):
    import copy

    f_ign = scenario["ignition"]["floor"]
    floors = sorted((int(k) for k in space["floors"]), key=config.FLOORS.index)
    upper = floors[floors.index(f_ign) + 1:]

    # 5. 위층으로 전파: 샘플(1층 발화)에서 2층에도 aset이 생기고, 발화 층 최소 aset보다 이르지 않음
    assert upper, "샘플에 위층이 없음"
    for f in upper:
        assert _cells(out, f), f"{f}층에 aset이 없음 (층간 전파 안 됨)"
        assert min(_cells(out, f)) >= min(_cells(out, f_ign)), f"{f}층 aset이 발화 층보다 이름"
    print("통과: 위층 전파 · 위층 aset ≥ 발화 층 aset")

    # 6. 아래층 전파 (v0.5, 연기보완_보고서 v1.0): 가장 위층에서 발화하면 아래층에 연기가 기록되고,
    #    아래층 aset이 있으면 발화 층 최소 aset보다 이르지 않음 (v0.4의 '아래층 전파 없음' 검사를 바꿈)
    sc = copy.deepcopy(scenario)
    top = floors[-1]
    grid = space["floors"][str(top)]["grid"]
    sc["ignition"] = {"floor": top, "cell": list(scenario["ignition"]["cell"])}
    if grid[sc["ignition"]["cell"][0]][sc["ignition"]["cell"][1]] != config.CELL_WALL:
        down = simulate_fire(space, sc)
        smoke_floors = {c[0] for fr in down["frames"] for c in fr["smoke"]}
        for f in floors[:-1]:
            assert f in smoke_floors, f"{f}층(아래층)에 연기가 없음 (아래층 전파 안 됨)"
            if _cells(down, f):
                assert min(_cells(down, f)) >= min(_cells(down, top)), f"{f}층 aset이 발화 층보다 이름"
        print("통과: 아래층 전파 · 아래층 aset ≥ 발화 층 aset")

    # 7. 계단이 없으면 v0.3과 같음: 다른 층 aset 전부 null, 발화 층 aset은 그대로
    sp = copy.deepcopy(space)
    sp["stairs"] = []
    flat = simulate_fire(sp, scenario)
    assert flat["aset"][str(f_ign)] == out["aset"][str(f_ign)], "계단 유무로 발화 층 aset이 바뀜"
    for f in upper:
        assert not _cells(flat, f), f"계단이 없는데 {f}층에 aset이 생김"
    print("통과: 계단 없으면 발화 층만 계산 (v0.3과 같음)")


# ---------------- 추가 검사 (v0.6 성장 등급 4종) ----------------
def growth_checks(space, scenario, out):
    import copy

    # 8. 네 등급 모두 규격대로 실행되고, 빠른 등급일수록 감지가 늦지 않음. fast는 기존 결과와 같음
    detect = {}
    for g in ("slow", "medium", "fast", "ultrafast"):
        sc = copy.deepcopy(scenario)
        sc["fire_growth"] = g
        log = simulate_fire(space, sc)
        check_fire_log(log, space)
        detect[g] = log["t_detect_s"]
        if g == "fast":
            assert log == out, "fast 결과가 기존과 다름"
    assert detect["ultrafast"] <= detect["fast"] <= detect["medium"] <= detect["slow"], detect
    print("통과: 성장 등급 4종 실행 · 감지 시각", detect)


if __name__ == "__main__":
    main()
