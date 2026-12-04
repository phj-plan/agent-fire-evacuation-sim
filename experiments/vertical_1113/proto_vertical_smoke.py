"""층간 연기 전파 사전 계산 (프로토타입, 공식 코드 미변경).
fire.py 식·값을 그대로 쓰고, 계단실 수직 거리 = 층 차 × FLOOR_HEIGHT_M(3.5 m, 표준 보고서 확정 가정값)만 추가.
사용: python -I proto_vertical_smoke.py <evac_sim 경로> <output 경로> <i> <j> [up|both] [수직속도 m/s, 0=수평과 같음] [층고 m, 기본 config]
  수직속도를 주면: 도달 시각 = 발화층 계단 도달 시각 + 층 차 × 3.5 m / 수직속도 (농도 감쇠 거리는 그대로 기하 거리)
"""
import heapq
import json
import math
import sys
from pathlib import Path

root, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(root))
import numpy as np  # noqa: E402
from common import config  # noqa: E402
from modules.fire import fire as F  # noqa: E402
from modules.fire.judge import _judge_one  # noqa: E402

ign_cell = (int(sys.argv[3]), int(sys.argv[4]))
mode = sys.argv[5] if len(sys.argv) > 5 else "both"
v_v = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
H = float(sys.argv[7]) if len(sys.argv) > 7 else config.FLOOR_HEIGHT_M  # 층고 민감도용
sp = json.loads((out / "space.json").read_text(encoding="utf-8"))
tj = json.loads((out / "trajectory.json").read_text(encoding="utf-8"))
sc = json.loads((root / "data" / "scenario.json").read_text(encoding="utf-8"))
sc["ignition"] = {"floor": 2, "cell": list(ign_cell)}
f_ign = 2
order = [int(k) for k in sorted(sp["floors"], key=lambda k: config.FLOORS.index(int(k)))]


def multi_source(grid, seeds, scale=1.0):
    """fire._path_distance와 같은 규칙(8방향, 모서리 끼임 금지)의 다중 시작점 버전."""
    rows, cols = grid.shape
    dist = np.full((rows, cols), np.inf)
    q = []
    for (i, j), d0 in seeds:
        if d0 < dist[i, j]:
            dist[i, j] = d0
            heapq.heappush(q, (d0, (i, j)))
    while q:
        d, (i, j) = heapq.heappop(q)
        if d > dist[i, j]:
            continue
        for di, dj, c in F.NEIGHBORS:
            ni, nj = i + di, j + dj
            if not (0 <= ni < rows and 0 <= nj < cols) or grid[ni, nj] == config.CELL_WALL:
                continue
            if di and dj and (grid[i, nj] == config.CELL_WALL or grid[ni, j] == config.CELL_WALL):
                continue
            nd = d + c * config.CELL_SIZE_M * scale
            if nd < dist[ni, nj]:
                dist[ni, nj] = nd
                heapq.heappush(q, (nd, (ni, nj)))
    return dist


grids = {f: np.array(sp["floors"][str(f)]["grid"]) for f in order}
dist = {f_ign: F._path_distance(grids[f_ign], ign_cell)}
tarr = {f_ign: dist[f_ign] / F.V_SMOKE_MPS}
# 계단 셀 거리 → 위·아래 층으로 층고만큼 더해 전파
idx = order.index(f_ign)
for direction in ([1, -1] if mode == "both" else [1]):
    k = idx
    while 0 <= k + direction < len(order):
        f0, f1 = order[k], order[k + direction]
        seeds = []
        for st in sp["stairs"]:
            if str(f0) in st["cells"] and str(f1) in st["cells"]:
                for i, j in st["cells"][str(f1)]:
                    seeds.append(((i, j), dist[f0][i, j] + H))
        dist[f1] = multi_source(grids[f1], seeds)
        vv = v_v if v_v > 0 else F.V_SMOKE_MPS
        tseeds = []
        for st in sp["stairs"]:
            if str(f0) in st["cells"] and str(f1) in st["cells"]:
                for i, j in st["cells"][str(f1)]:
                    tseeds.append(((i, j), tarr[f0][i, j] + H / vv))
        tarr[f1] = multi_source(grids[f1], tseeds, scale=1.0 / F.V_SMOKE_MPS)
        k += direction

alpha = F.ALPHA_BY_GROWTH["fast"]
aset = {}
smax = {}
for f, d in dist.items():
    is_wall = grids[f] == config.CELL_WALL
    t_arr = tarr[f]
    kc = F.K0 * np.exp(-d / F.LAMBDA_M)
    s = np.zeros(d.shape)
    a = np.full(d.shape, np.inf)
    for t in range(sc["duration_s"] + 1):
        q = min(alpha * t * t, F.Q_MAX_KW)
        act = (t >= t_arr) & ~is_wall
        s = np.where(act, s + kc * min(q / F.Q_REF_KW, 1.0) * (1 - s), s)
        bad = (F.T0_C + F.TEMP_PER_S_C * s > F.LIM_TEMP_C) | (np.where(s > 0, 1 / np.maximum(s, 1e-12), np.inf) < F.LIM_VIS_M)
        a = np.where(bad & np.isinf(a), t, a)
    aset[str(f)] = [[None if (is_wall[i, j] or np.isinf(a[i, j])) else int(a[i, j]) for j in range(d.shape[1])] for i in range(d.shape[0])]
    stair_cells = [tuple(c) for st in sp["stairs"] for c in st["cells"].get(str(f), [])]
    fin = a[~np.isinf(a)]
    smax[f] = (max(s[c] for c in stair_cells) if stair_cells else 0, int(np.sum(~np.isinf(a))), int(fin.min()) if fin.size else None)

for f in order:
    if f in smax:
        sm, n, amin = smax[f]
        st_d = min(dist[f][tuple(c)] for st in sp["stairs"] for c in st["cells"].get(str(f), []))
        print(f"  층 {f}: 발화점→가장 가까운 계단칸 경로거리 {st_d:.1f} m, 900 s 계단칸 연기 최대 {sm:.3f}, ASET 칸 {n}, 최소 ASET {amin} s")
    else:
        print(f"  층 {f}: 전파 없음")
# 기존 trajectory 재판정 (shortest는 경로가 aset과 무관 → 그대로 재사용 가능)
if tuple(sc["ignition"]["cell"]) == (54, 32):
    for f in order:
        aset.setdefault(str(f), [[None] * len(grids[f][0]) for _ in grids[f]])
    dead = 0
    for aid, a in tj["agents"].items():
        ok, _, _ = _judge_one(a["positions"], a["exit_t"], aset, sc["duration_s"])
        dead += not ok
    print(f"  재판정(206호, 기존 trajectory): 미생존 {dead}명 / {len(tj['agents'])}")
