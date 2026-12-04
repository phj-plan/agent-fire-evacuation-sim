"""
통합 실행 — 표준 v1.0
실행: evac_sim 폴더에서  python main.py
 - 모듈을 정해진 순서로 실행하고 각 출력을 규격 검사한다.
 - 아직 구현되지 않은 모듈(NotImplementedError)은 샘플 출력으로 대신한다. → 점진 통합
 - 앞 단계가 실제 모듈이라 뒤 단계 샘플과 연결되지 않으면 [중단]을 출력하고 정상 종료한다. (부록 I)
 - 끝까지 실행되면 웹 뷰어용 output/sim_log.json을 만든다.
 - 입력 파일은 data 폴더에 있으면 그것을, 없으면 샘플을 쓴다 (scenario.json, timetable.csv, cafeteria.csv).
"""

from common import config
from common.io import load_json, save_json
from common.validate import (
    check_scenario,
    check_space,
    check_people,
    check_fire_log,
    check_routes,
    check_trajectory,
    check_result,
)
from modules.space.space import build_space
from modules.people.people import generate_people
from modules.fire.fire import simulate_fire
from modules.movement.movement import plan_routes
from modules.crowd.crowd import simulate_crowd
from modules.fire.judge import judge

SAMPLE = config.SAMPLE_DIR
OUT = config.OUTPUT_DIR


real_before = []  # 지금까지 실제 모듈로 실행된 단계 이름


class StopPipeline(Exception):
    """뒤 단계 샘플이 앞 단계 실제 결과와 연결되지 않아 더 진행할 수 없음 (오류 아님)."""


def pick(filename, sample_name):
    """data 폴더에 파일이 있으면 그것을, 없으면 샘플 파일 경로를 돌려준다."""
    path = config.DATA_DIR / filename
    if path.exists():
        return path
    print(f"[안내] data/{filename} 없음 → 샘플 {sample_name} 사용")
    return SAMPLE / sample_name


def run_stage(name, func, args, check, check_args=()):
    """모듈 하나를 실행. 미구현이면 샘플로 대체. 결과는 output/<name>.json으로 저장."""
    try:
        data = func(*args)
        tag = "모듈"
    except NotImplementedError:
        data = load_json(SAMPLE / f"{name}.json")
        tag = "샘플"
    if tag == "샘플" and real_before:
        try:
            check(data, *check_args)
        except ValueError:
            print(
                f"[중단] {name}: 앞 단계({', '.join(real_before)})의 실제 결과와 샘플 {name}이 맞지 않음 "
                f"→ {name} 단계의 실제 모듈이 필요함 (정상 동작, 부록 I-3)"
            )
            raise StopPipeline
        print(f"[주의] {name}: 앞 단계가 실제 모듈인데 샘플 사용 → 결과 수치는 의미 없음 (연결 확인용)")
    else:
        check(data, *check_args)  # 실제 모듈 결과가 규격에 어긋나면 여기서 오류가 난다
    if tag == "모듈":
        real_before.append(name)
    save_json(data, OUT / f"{name}.json")
    print(f"[{tag}] {name} OK")
    return data


def agent_state(tr, res, t):
    if not res["survived"] and t >= res["fail_t"]:
        return config.STATE_DEAD
    if tr["exit_t"] is not None and t >= tr["exit_t"]:
        return config.STATE_EXITED
    if t < tr["start_move_t"]:
        return config.STATE_WAIT
    return config.STATE_MOVE


def build_sim_log(scenario, people, fire_log, trajectory, result):
    ids = [a["agent_id"] for a in people["agents"]]
    res = {r["agent_id"]: r for r in result["agents"]}
    fire_by_t = {fr["t"]: fr for fr in fire_log["frames"]}
    frames = []
    for t in range(0, scenario["duration_s"] + 1, config.LOG_INTERVAL_S):
        agents = []
        for aid in ids:
            tr = trajectory["agents"][aid]
            pos = tr["positions"]
            k = min(t // trajectory["dt_s"], len(pos) - 1)  # 끝난 뒤에는 마지막 위치 유지
            _, f, i, j = pos[k]
            agents.append([f, i, j, agent_state(tr, res[aid], t)])
        fr = fire_by_t.get(t, {"flame": [], "smoke": []})
        frames.append({"t": t, "agents": agents, "flame": fr["flame"], "smoke": fr["smoke"]})
    return {
        "version": config.SPEC_VERSION,
        "scenario": scenario,
        "space_file": "space.json",
        "log_interval_s": config.LOG_INTERVAL_S,
        "agent_ids": ids,
        "frames": frames,
    }


def main(scenario_path=None):
    if scenario_path is None:
        scenario_path = pick("scenario.json", "scenario.json")
    scenario = load_json(scenario_path)
    check_scenario(scenario)
    space = run_stage("space", build_space, (config.DATA_DIR,), check_space)
    check_scenario(scenario, space)
    csv_paths = (pick("timetable.csv", "timetable_sample.csv"), pick("cafeteria.csv", "cafeteria_sample.csv"))
    people = run_stage("people", generate_people, (space, scenario) + csv_paths, check_people, (space,))
    fire_log = run_stage("fire_log", simulate_fire, (space, scenario), check_fire_log, (space,))
    routes = run_stage(
        "routes", plan_routes, (space, people, fire_log, scenario), check_routes, (people, space)
    )
    trajectory = run_stage(
        "trajectory",
        simulate_crowd,
        (space, people, routes, fire_log, scenario),
        check_trajectory,
        (people, scenario),
    )
    result = run_stage(
        "result", judge, (space, routes, trajectory, fire_log, scenario), check_result, (people,)
    )
    save_json(build_sim_log(scenario, people, fire_log, trajectory, result), OUT / "sim_log.json")
    print("sim_log.json 생성 완료 / 요약:", result["summary"])


if __name__ == "__main__":
    try:
        main()
    except StopPipeline:
        print("통합 실행 종료: 실제 모듈 단계는 모두 규격 OK. 뒤 단계 모듈이 준비되면 다시 실행")
