"""
task ⑤ 재난 확산·판정 (확산) — 표준 v1.0
이 파일의 함수 이름·인자·반환 형식은 바꾸지 않는다. (변경은 부록 K 절차)
내부 구현(보조 함수, 클래스, 모듈 고유 상수 추가 등)은 자유.

모델: 프로젝트보고서(재난확산과판정) 4.1·4.2, 프로토타입 fire_sim.py와 같은 식
  - 화재 성장: t² 화재 Q(t) = α t², 상한 Q_MAX_KW
  - 화염 확산: 연소 면적 A = Q / q″ 만큼 발화점에서 가까운 가연 셀(실 내부 셀)부터 점화
  - 연기 확산: 벽을 우회한 최단거리 / 전파 속도 = 연기 선단 도달 시각, 이후 농도 s 누적 (CA)
  - ASET: 온도 60 °C 초과 또는 가시거리 5 m 미만을 처음 넘은 시각
  - 초기 화재 크기(선택): scenario["ignition"]["radius_m"] (기본 0 = 점 불씨)
  - 층간 연기 전파(v0.4): 층간연기전파_보고서 v1.0(1113) — 계단 칸으로 위층에만 전파,
    층고 config.FLOOR_HEIGHT_M [가정값], 계단실 수직 선단 속도 V_SMOKE_VERT_MPS. 농도·판정 식은 위와 같음
  - 연기 보완(v0.5): 연기보완_보고서 v1.0(1204) — 11/13 회의 피드백 반영
    수평 선단 속도 0.3 → 0.5 m/s, 계단 칸으로 아래층에도 전파(V_SMOKE_DOWN_MPS [가정값]), λ 8 m 유지
  - 성장 등급(v0.6): slow·medium·ultrafast 추가 (NFPA 72 표준 α). 기본·기존 결과는 fast 그대로
"""

import copy
import heapq
import math

import numpy as np

from common import config
from common.validate import check_fire_log

# ---------------- 모듈 고유 파라미터 (근거는 README 표와 같음) ----------------
# t² 성장계수 α (kW/s²) — NFPA 72 Annex B 표준 등급 (1,055 kW 도달 시간 600·300·150·75 s)
#   fast는 보고서 4.2 값 그대로, v0.6에서 나머지 세 등급 추가 (규격 GROWTHS와 같은 네 등급)
ALPHA_BY_GROWTH = {"slow": 0.00293, "medium": 0.01172, "fast": 0.0469, "ultrafast": 0.1876}
Q_MAX_KW = 3000.0  # 최대 열방출률 — 보고서 4.2 [가정값]
Q_PP_KW_M2 = 500.0  # 단위면적당 열방출률 q″ — 보고서 4.2 [가정값]
V_SMOKE_MPS = 0.5  # 연기 수평 전파 속도 — v0.5: 0.3 → 0.5 (연기보완_보고서 v1.0 2.1:
#                    소방방재청 2012 매뉴얼 p.1·소방전술Ⅰ 2019 p.30 수평 0.5~1 m/s의 하한)
K0 = 0.005  # 연기 농도 증가율 — fire_sim.py [가정값]
LAMBDA_M = 8.0  # 증가율 감쇠 거리 — fire_sim.py [가정값]
Q_REF_KW = 1000.0  # 증가율 기준 열방출률 — fire_sim.py [가정값]
T0_C = 20.0  # 초기 온도 — fire_sim.py
TEMP_PER_S_C = 150.0  # 온도 환산 T = T0 + 150·s — fire_sim.py [가정값]
LIM_TEMP_C = 60.0  # 인명안전 기준 온도 — 보고서 4.2
LIM_VIS_M = 5.0  # 인명안전 기준 가시거리 — 보고서 4.2 (V = C/K, C = 3, K = 3s → V = 1/s)
ALARM_DELAY_S = 30  # 감지 → 경보 — 보고서 4.2
DETECT_S = 0.02  # 감지기 작동 연기 농도 — fire_sim.py [가정값]
FLAME_REACH_M = 6.0  # 화염이 번질 수 있는 발화점 경로 거리 한계 — fire_sim.py [가정값]
RADIUS_MAX_M = 1.4  # 초기 화재 반경 상한 (≈ √(Q_MAX / q″ / π) = 1.38 m, 시작 세기는 Q_MAX로 제한)
V_SMOKE_VERT_MPS = 1.5  # 계단실 수직 연기 선단 속도 (화재 초기) — 층간연기전파_보고서 v1.0 4.2
#                         (소방방재청 2012 특별피난계단 제연설비 업무처리매뉴얼 p.1, 소방전술Ⅰ 2019 p.30)
V_SMOKE_DOWN_MPS = 0.3  # 계단실 아래층 방향 선단 속도 — 연기보완_보고서 v1.0 2.2 [가정값]
#                         (식은 연기 하강 관찰: Kubicki 외 2019, 속도 문헌값 없음 → v0.4 수평값 재사용)

# 8방향 이웃 (di, dj, 거리 배수)
NEIGHBORS = [
    (-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
    (-1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (1, 1, math.sqrt(2)),
]


def _spread(grid, seeds, per_m=1.0):
    """여러 시작 셀 seeds [((i, j), 시작값), ...]에서 벽을 우회해 퍼지는 최솟값 지도.
    한 칸 이동마다 '거리(m) × per_m'을 더한다 → per_m = 1이면 거리(m), 1/속도면 시각(s).
    대각 이동 때 벽 모서리 끼임 금지. (fire_sim.dijkstra와 같은 방식 — heapq: 가장 작은 값부터 꺼내는 우선순위 큐)"""
    rows, cols = grid.shape
    dist = np.full((rows, cols), np.inf)
    queue = []
    for cell, v0 in seeds:
        if v0 < dist[cell]:
            dist[cell] = v0
            heapq.heappush(queue, (v0, cell))
    while queue:
        d, (i, j) = heapq.heappop(queue)
        if d > dist[i, j]:
            continue
        for di, dj, c in NEIGHBORS:
            ni, nj = i + di, j + dj
            if not (0 <= ni < rows and 0 <= nj < cols) or grid[ni, nj] == config.CELL_WALL:
                continue
            if di != 0 and dj != 0 and (grid[i, nj] == config.CELL_WALL or grid[ni, j] == config.CELL_WALL):
                continue
            nd = d + c * config.CELL_SIZE_M * per_m
            if nd < dist[ni, nj]:
                dist[ni, nj] = nd
                heapq.heappush(queue, (nd, (ni, nj)))
    return dist


def _path_distance(grid, start):
    """start 셀에서 모든 셀까지 벽을 우회한 최단거리(m)."""
    return _spread(grid, [(start, 0.0)])


def _floor_order(space):
    """space에 있는 층을 config.FLOORS 순서(아래 → 위)로."""
    return sorted((int(k) for k in space["floors"]), key=config.FLOORS.index)


def _upper_floors(space, f_ign):
    """발화 층보다 위에 있는 층 목록 (가까운 층부터)."""
    order = _floor_order(space)
    return order[order.index(f_ign) + 1:]


def _lower_floors(space, f_ign):
    """발화 층보다 아래에 있는 층 목록 (가까운 층부터)."""
    order = _floor_order(space)
    return order[:order.index(f_ign)][::-1]


def _next_layer(space, layers, src, f, v_vert_mps):
    """src 층의 계단 칸에서 바로 이웃한 f 층으로 연기를 넘긴다 (같은 stair_id, 같은 [i, j]).
    f 층 계단 칸: 거리 = src 거리 + 층고, 도달 시각 = src 도달 시각 + 층고 / v_vert_mps.
    f 층 안에서는 수평 규칙(거리 → V_SMOKE_MPS로 나눈 시각)을 그대로 씀. 닿는 계단이 없으면 None."""
    d_src, t_src = layers[src]
    d_seeds, t_seeds = [], []
    for st in space["stairs"]:
        if str(src) in st["cells"] and str(f) in st["cells"]:
            for i, j in st["cells"][str(f)]:
                if np.isfinite(d_src[i, j]):
                    d_seeds.append(((i, j), d_src[i, j] + config.FLOOR_HEIGHT_M))
                    t_seeds.append(((i, j), t_src[i, j] + config.FLOOR_HEIGHT_M / v_vert_mps))
    if not d_seeds:
        return None
    grid = np.array(space["floors"][str(f)]["grid"])
    return (_spread(grid, d_seeds), _spread(grid, t_seeds, 1.0 / V_SMOKE_MPS))


def _vertical_layers(space, f_ign, d_ign):
    """층간 연기 전파: 발화 층에서 계단 칸을 따라 위층(v0.4)과 아래층(v0.5)으로.
    반환: {층: (거리 지도 m, 연기 선단 도달 시각 지도 s)} — 발화 층 포함."""
    layers = {f_ign: (d_ign, d_ign / V_SMOKE_MPS)}
    for direction, floors, v_mps in (("up", _upper_floors(space, f_ign), V_SMOKE_VERT_MPS),
                                     ("down", _lower_floors(space, f_ign), V_SMOKE_DOWN_MPS)):
        src = f_ign
        for f in floors:
            nxt = _next_layer(space, layers, src, f, v_mps)
            if nxt is None:  # 연기가 닿는 계단이 없으면 그 너머 층도 전파 없음
                break
            layers[f] = nxt
            src = f
    return layers


def _check_input(space, scenario):
    """시나리오 값이 이 모듈이 계산할 수 있는 범위인지 확인한다."""
    growth = scenario["fire_growth"]
    if growth not in ALPHA_BY_GROWTH:
        raise ValueError(f"fire_growth '{growth}'는 지원하지 않음 ({list(ALPHA_BY_GROWTH)} 중 하나)")
    ign = scenario["ignition"]
    radius_m = ign.get("radius_m", 0)
    if not (0 <= radius_m <= RADIUS_MAX_M):
        raise ValueError(f"ignition.radius_m은 0 ~ {RADIUS_MAX_M} m (입력: {radius_m})")
    fl = space["floors"].get(str(ign["floor"]))
    if fl is None:
        raise ValueError(f"발화 층 {ign['floor']}이 space에 없음")
    i, j = ign["cell"]
    if not (0 <= i < fl["rows"] and 0 <= j < fl["cols"]) or fl["grid"][i][j] == config.CELL_WALL:
        raise ValueError(f"발화 셀 {ign['cell']}은 격자 안의 이동 가능 셀이어야 함")
    return growth, radius_m


def simulate_fire(space, scenario):
    """발화 지점에서 화염·연기 확산을 계산하고 셀별 ASET 지도를 만든다.

    입력
      space    : space dict (부록 E-2)
      scenario : scenario dict (부록 E-1) — ignition, fire_growth, duration_s 사용
    반환
      fire_log dict — 부록 E-4 규격
    """
    growth, radius_m = _check_input(space, scenario)
    alpha = ALPHA_BY_GROWTH[growth]
    ign = scenario["ignition"]
    f_ign = ign["floor"]
    fk = str(f_ign)
    start = (ign["cell"][0], ign["cell"][1])
    duration_s = scenario["duration_s"]

    grid = np.array(space["floors"][fk]["grid"])
    rows, cols = grid.shape
    is_wall = grid == config.CELL_WALL

    # 가연 셀 = 발화 층 실(room)의 내부 셀
    room = np.zeros((rows, cols), dtype=bool)
    for rm in space["rooms"]:
        if rm["floor"] == f_ign:
            for i, j in rm["cells"]:
                room[i, j] = True
    room &= ~is_wall

    # 화염 후보: 발화점에서 가까운 가연 셀부터 (거리 → i → j 순)
    d_ign = _path_distance(grid, start)
    candidates = []
    for i in range(rows):
        for j in range(cols):
            if room[i, j] and d_ign[i, j] < FLAME_REACH_M:
                candidates.append((d_ign[i, j], (i, j)))
    candidates.sort()

    # 층별 계산 준비: 발화 층 + 계단으로 이어진 위층(v0.4)·아래층(v0.5)
    layers = _vertical_layers(space, f_ign, d_ign)
    floors = list(layers)  # 발화 층이 첫 번째
    walls, t_arrive, k_cell, s, aset = {}, {}, {}, {}, {}
    for f in floors:
        d_f, t_f = layers[f]
        walls[f] = is_wall if f == f_ign else np.array(space["floors"][str(f)]["grid"]) == config.CELL_WALL
        t_arrive[f] = t_f  # 연기 선단 도달 시각 (도달 불가 셀은 inf)
        k_cell[f] = K0 * np.exp(-d_f / LAMBDA_M)  # 셀별 연기 농도 증가율 (d = 계단 수직 거리 포함)
        s[f] = np.zeros(d_f.shape)
        aset[f] = np.full(d_f.shape, np.inf)

    # 초기 화재 크기: 반경 r0 불 = 불씨가 t_off초 자란 상태에서 시작
    q0_kw = min(Q_PP_KW_M2 * math.pi * radius_m**2, Q_MAX_KW)
    t_off_s = math.sqrt(q0_kw / alpha)

    burning = np.zeros((rows, cols), dtype=bool)  # 화염은 발화 층에만
    t_detect = None
    frames = []

    for step in range(int(duration_s / config.DT_S) + 1):
        t = step * config.DT_S
        te = t + t_off_s
        q_kw = min(alpha * te * te, Q_MAX_KW)
        n_burn = int((q_kw / Q_PP_KW_M2) / (config.CELL_SIZE_M * config.CELL_SIZE_M))
        for _, c in candidates[:n_burn]:
            burning[c] = True

        for f in floors:
            sf = s[f]
            active = (t >= t_arrive[f]) & ~walls[f]
            sf = np.where(active, sf + k_cell[f] * min(q_kw / Q_REF_KW, 1.0) * (1 - sf) * config.DT_S, sf)
            if f == f_ign:
                sf[burning] = 1.0
            temp = T0_C + TEMP_PER_S_C * sf
            with np.errstate(divide="ignore"):
                vis = np.where(sf > 0, 1.0 / sf, np.inf)
            bad = (temp > LIM_TEMP_C) | (vis < LIM_VIS_M)
            if f == f_ign:
                bad = bad | burning
            aset[f] = np.where(bad & np.isinf(aset[f]), t, aset[f])
            s[f] = sf
        if t_detect is None and s[f_ign][start] >= DETECT_S:
            t_detect = t

        if t % config.LOG_INTERVAL_S == 0:
            flame = [[f_ign, int(i), int(j)] for i, j in zip(*np.nonzero(burning))]
            smoke = []
            for f in floors:
                for i, j in zip(*np.nonzero((s[f] >= config.SMOKE_MIN) & ~walls[f])):
                    smoke.append([f, int(i), int(j), min(round(float(s[f][i, j]), 2), 1.0)])
            frames.append({"t": int(t), "flame": flame, "smoke": smoke})

    # 감지되지 않으면 시뮬레이션 끝 시각을 감지·경보 시각으로 둔다 (구현 선택, README 참고)
    if t_detect is None:
        t_detect = duration_s
        t_alarm = duration_s
    else:
        t_alarm = int(t_detect) + ALARM_DELAY_S

    # ASET: 발화 층·위층·아래층은 계산값, 연기가 닿지 않는 층은 끝까지 안전(null). 벽과 끝까지 안전한 셀은 null
    aset_out = {}
    for key, fl in space["floors"].items():
        f = int(key)
        if f in aset:
            a, w = aset[f], walls[f]
            aset_out[key] = [
                [None if (w[i, j] or np.isinf(a[i, j])) else int(a[i, j]) for j in range(fl["cols"])]
                for i in range(fl["rows"])
            ]
        else:
            aset_out[key] = [[None] * fl["cols"] for _ in range(fl["rows"])]

    out = {
        "version": config.SPEC_VERSION,
        "scenario_id": scenario["scenario_id"],
        "ignition": copy.deepcopy(ign),  # scenario.ignition 그대로 복사 (입력 dict와 분리)
        "t_detect_s": int(t_detect),
        "t_alarm_s": int(t_alarm),
        "duration_s": duration_s,
        "log_interval_s": config.LOG_INTERVAL_S,
        "aset": aset_out,
        "frames": frames,
    }
    check_fire_log(out, space)
    return out
