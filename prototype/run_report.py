from pathlib import Path
import csv, json, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from fire_sim import *

plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False
OUT = str(Path(__file__).parent / "out") + "/"
import os; os.makedirs(OUT, exist_ok=True)

g, rooms = build_floor()
IGN = (4, 42)                                   # 북측 4번 실 중앙 발화
aset, t_det, snaps, log = run_fire(g, IGN)
agents = place_agents(g, rooms)
EXA = [(y, 0) for y in range(10, 14)]; EXB = [(y, 59) for y in range(10, 14)]
strategies = {"최단 출구": {"A": EXA, "B": EXB}, "출구 A 고정": {"A": EXA}, "출구 B 고정": {"B": EXB}}
PRE = [60, 120, 180]

rows = []; detail = None
for pre in PRE:
    t_start = t_det + T_ALARM + pre
    for name, ex in strategies.items():
        r = judge(g, agents, aset, t_start, ex)
        safe = sum(a["safe"] for a in r)
        rows.append(dict(pre_s=pre, strategy=name, t_start=t_start, agents=len(r), safe=safe,
                         rate=round(100 * safe / len(r), 1),
                         rset_max=max(a["rset_s"] for a in r)))
        if pre == 120 and name == "최단 출구": detail = r

# 복도(피난 경로) ASET: 최초 한계 초과 시각
corr = aset[10:14, 1:59]
summary = dict(t_detect=t_det, t_alarm=t_det + T_ALARM,
               aset_first_corridor=float(corr.min()),
               aset_exitA=float(aset[10:14, 1].min()), aset_exitB=float(aset[10:14, 58].min()),
               aset_fire_room_door=float(aset[9, 45:47].min()))
print(json.dumps(summary, ensure_ascii=False, indent=1))
for r in rows: print(r)

with open(OUT + "scenario_result.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
with open(OUT + "agent_result_pre120.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=detail[0].keys()); w.writeheader(); w.writerows(detail)
with open(OUT + "fire_log.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["t_s", "HRR_kW", "burning_cells", "smoke_cells", "untenable_cells"]); w.writerows(log)
json.dump(summary, open(OUT + "summary.json", "w"), ensure_ascii=False, indent=1)

ext = [0, 30, 12, 0]
# 그림 1: 시간별 연기 농도 스냅샷
fig, axs = plt.subplots(2, 2, figsize=(12, 5.6))
for ax, (t, (s, b)) in zip(axs.flat, snaps.items()):
    img = np.ma.masked_where(g == WALL, s)
    ax.imshow(np.where(g == WALL, 1, np.nan), cmap=ListedColormap(["#333"]), extent=ext)
    im = ax.imshow(img, cmap="Greys", vmin=0, vmax=0.5, extent=ext)
    fy, fx = np.where(b); ax.scatter(fx * CELL + .25, fy * CELL + .25, s=6, c="#e8590c", marker="s")
    ax.scatter(IGN[1] * CELL + .25, IGN[0] * CELL + .25, marker="*", s=90, c="red")
    ax.set_title(f"t = {t:.0f} s   (HRR {min(ALPHA*t*t, Q_MAX):.0f} kW)", fontsize=10); ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
fig.colorbar(im, ax=axs, shrink=.8, label="연기 농도 s")
fig.suptitle("그림 4-1. 시간에 따른 화염(주황)·연기(회색) 확산", fontsize=12)
plt.savefig(OUT + "fig1_spread_snapshots.png", dpi=150, bbox_inches="tight"); plt.close()

# 그림 2: ASET 지도 + 에이전트 판정
fig, ax = plt.subplots(figsize=(12, 5))
a = np.where(np.isinf(aset), np.nan, aset); a = np.ma.masked_where(g == WALL, a)
ax.imshow(np.where(g == WALL, 1, np.nan), cmap=ListedColormap(["#333"]), extent=ext)
im = ax.imshow(a, cmap="RdYlGn", vmin=0, vmax=600, extent=ext)
for d in detail:
    ax.scatter(d["x"] * CELL + .25, d["y"] * CELL + .25, s=14,
               c="#1c7ed6" if d["safe"] else "black", marker="o" if d["safe"] else "x")
ax.set_title("그림 4-2. 셀별 ASET 지도와 에이전트 판정 (피난개시지연 120 s, 최단 출구)  ● 생존  × 미생존", fontsize=11)
ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)"); fig.colorbar(im, ax=ax, label="ASET (s)")
plt.savefig(OUT + "fig2_aset_map.png", dpi=150, bbox_inches="tight"); plt.close()

# 그림 3: 시나리오별 생존율
fig, ax = plt.subplots(figsize=(8, 4))
wd = .25
for i, name in enumerate(strategies):
    v = [r["rate"] for r in rows if r["strategy"] == name]
    bars = ax.bar(np.arange(len(PRE)) + (i - 1) * wd, v, wd, label=name)
    ax.bar_label(bars, fmt="%.0f", fontsize=8)
ax.set_xticks(range(len(PRE)), [f"{p} s" for p in PRE]); ax.set_xlabel("피난 개시 지연 시간")
ax.set_ylabel("생존율 (%)"); ax.set_ylim(0, 110); ax.legend()
ax.set_title("그림 4-3. 피난 개시 지연·출구 전략별 생존율")
plt.savefig(OUT + "fig3_survival.png", dpi=150, bbox_inches="tight"); plt.close()
