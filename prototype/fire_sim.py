"""
Task 5. 재난 확산 + 판정 프로토타입 (화재)
- 공간 : 0.5 m 격자 (task 1 공간 표현과 동일 단위)
- 시간 : dt = 1 s
- 화재 : t² 화재 성장 + 연소 면적 기반 화염 확산
- 연기 : 거리 기반 도달 + 셀별 연기 농도 누적 (CA)
- 판정 : 셀별 ASET 지도 + 에이전트 경로 기반 RSET 비교
※ 테스트용 가상 층 평면(30 m x 12 m)으로 검증한 것이며, 실제 죽헌정보관 격자는 task 1 결과를 받아 교체한다.
"""
import heapq, math, csv, json
import numpy as np

# ---------------- 1. 파라미터 ----------------
CELL = 0.5            # m, 셀 한 변
DT = 1.0              # s
T_END = 900           # s
ALPHA = 0.0469        # kW/s², t² fast (NFPA 72 분류)
Q_MAX = 3000.0        # kW, 환기 지배 상한(가정)
Q_PP = 500.0          # kW/m², 단위면적당 열방출률(가정)
V_SMOKE = 0.3         # m/s, 연기 수평 전파 속도(가정)
K0, LAMBDA, Q_REF = 0.005, 8.0, 1000.0   # 연기 농도 증가율 계수(가정)
T0 = 20.0             # °C
LIM_TEMP = 60.0       # °C   (성능위주설계 인명안전 기준)
LIM_VIS = 5.0         # m    (성능위주설계 인명안전 기준)
WALK = 1.2            # m/s, 보행 속도
T_ALARM = 30.0        # s, 감지 → 경보
DETECT_S = 0.02       # 감지기 작동 연기 농도(가정)

WALL, FLOOR, ROOM, EXIT = 0, 1, 2, 3

# ---------------- 2. 테스트 평면 ----------------
def build_floor():
    W, H = 60, 24
    g = np.full((H, W), WALL, dtype=int)
    g[10:14, 1:59] = FLOOR                       # 복도
    rooms = []
    for x0 in (1, 13, 25, 37, 49):
        x1 = min(x0 + 11, 59)
        g[1:9, x0:x1] = ROOM;  rooms.append(("N", x0, x1))
        g[15:23, x0:x1] = ROOM; rooms.append(("S", x0, x1))
        g[9, x0 + 8:x0 + 10] = FLOOR             # 북측 실 출입문(2셀 = 1 m)
        g[14, x0 + 1:x0 + 3] = FLOOR             # 남측 실 출입문
    g[10:14, 0] = EXIT                           # 출구 A (좌측 계단)
    g[10:14, 59] = EXIT                          # 출구 B (우측 계단)
    return g, rooms

NB = [(-1,0,1),(1,0,1),(0,-1,1),(0,1,1),(-1,-1,math.sqrt(2)),(-1,1,math.sqrt(2)),(1,-1,math.sqrt(2)),(1,1,math.sqrt(2))]

def dijkstra(g, sources):
    """벽을 통과하지 않는 최단거리(m). 대각 이동 시 벽 모서리 끼임 방지."""
    H, W = g.shape
    d = np.full((H, W), np.inf); prev = {}
    pq = []
    for s in sources:
        d[s] = 0; heapq.heappush(pq, (0, s))
    while pq:
        dist, (y, x) = heapq.heappop(pq)
        if dist > d[y, x]: continue
        for dy, dx, c in NB:
            ny, nx = y + dy, x + dx
            if not (0 <= ny < H and 0 <= nx < W) or g[ny, nx] == WALL: continue
            if dy and dx and (g[y, nx] == WALL or g[ny, x] == WALL): continue
            nd = dist + c * CELL
            if nd < d[ny, nx]:
                d[ny, nx] = nd; prev[(ny, nx)] = (y, x); heapq.heappush(pq, (nd, (ny, nx)))
    return d, prev

# ---------------- 3. 화재·연기 확산 ----------------
def run_fire(g, ign):
    H, W = g.shape
    # 화염: 발화점에서 가까운 가연 셀(실 내부)부터 연소 면적만큼 점화
    d_ign, _ = dijkstra(g, [ign])
    room_cells = sorted([(d_ign[y, x], (y, x)) for y in range(H) for x in range(W)
                         if g[y, x] == ROOM and np.isfinite(d_ign[y, x]) and d_ign[y, x] < 6.0])
    t_arr = d_ign / V_SMOKE                      # 연기 선단 도달 시각
    k_cell = K0 * np.exp(-d_ign / LAMBDA)
    s = np.zeros((H, W)); burning = np.zeros((H, W), bool)
    aset = np.full((H, W), np.inf)               # 셀별 ASET
    t_detect = None; snaps = {}; log = []
    for step in range(int(T_END / DT) + 1):
        t = step * DT
        Q = min(ALPHA * t * t, Q_MAX)
        n_burn = int((Q / Q_PP) / (CELL * CELL))
        for _, c in room_cells[:n_burn]:
            burning[c] = True
        active = (t >= t_arr) & (g != WALL)
        s = np.where(active, s + k_cell * min(Q / Q_REF, 1.0) * (1 - s) * DT, s)
        s[burning] = 1.0
        temp = T0 + 150.0 * s                    # 단순 환산(가정)
        with np.errstate(divide="ignore"):
            vis = np.where(s > 0, 1.0 / s, np.inf)   # V = C/K, C=3, K=3s
        bad = (temp > LIM_TEMP) | (vis < LIM_VIS) | burning
        aset = np.where(bad & np.isinf(aset), t, aset)
        if t_detect is None and s[ign] >= DETECT_S:
            t_detect = t
        if step % 10 == 0:
            log.append((t, round(Q, 1), int(burning.sum()), int(((s > 0.01) & (g != WALL)).sum()),
                        int((bad & (g != WALL)).sum())))
        if t in (60, 180, 300, 480):
            snaps[t] = (s.copy(), burning.copy())
    return aset, t_detect, snaps, log

# ---------------- 4. 에이전트 배치·판정 ----------------
def place_agents(g, rooms, per_room=20, seed=7):
    rng = np.random.default_rng(seed); agents = []
    for side, x0, x1 in rooms:
        ys = range(2, 8) if side == "N" else range(16, 22)
        cells = [(y, x) for y in ys for x in range(x0 + 1, x1 - 1) if g[y, x] == ROOM]
        for i in rng.choice(len(cells), per_room, replace=False):
            agents.append(cells[i])
    return agents

def judge(g, agents, aset, t_start, exits):
    """경로 위 모든 셀에서 '도착 시각 < 셀 ASET'이면 생존."""
    maps = {k: dijkstra(g, v) for k, v in exits.items()}
    res = []
    for a in agents:
        k = min(maps, key=lambda e: maps[e][0][a])   # 선택 출구(목적지)
        d, prev = maps[k]
        path = [a]
        while path[-1] in prev: path.append(prev[path[-1]])
        total = d[a]; ok = True; fail_t = None
        for c in path:
            t_here = t_start + (total - d[c]) / WALK
            if t_here >= aset[c]:
                ok = False; fail_t = t_here; break
        rset = t_start + total / WALK
        res.append(dict(y=a[0], x=a[1], exit=k, dist_m=round(total, 1), rset_s=round(rset, 1),
                        safe=ok, fail_t=None if ok else round(fail_t, 1)))
    return res
