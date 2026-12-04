"""
보고서(1113, 층간 연기 전파)용 그림 — 실행 결과 파일만 읽어 그림을 만든다.
실행: sim_lab 폴더에서  ../evac_sim/.venv/bin/python make_report_figs_1113.py
입력: evac_sim/output/space.json, evac_sim/output/vertical_1113/{206,201,corr}/result.json·fire_log.json
출력: evac_sim/output/vertical_1113/figs/
스타일은 make_report_figs.py(1002)와 같게 맞춤 (글꼴·색·magma 0~900 s)
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
EVAC = HERE.parent / "evac_sim"
RES = EVAC / "output" / "vertical_1113"
OUT = RES / "figs"

CASES = [("206", "206호 [54, 32]"), ("201", "201호 [21, 57]"), ("corr", "계단 앞 복도 [28, 57]")]

for fam in ["AppleGothic", "Apple SD Gothic Neo", "NanumGothic", "Malgun Gothic", "Noto Sans CJK KR"]:
    if any(fam == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = fam
        break
plt.rcParams["axes.unicode_minus"] = False

INK, SUB, GRID = "#0b0b0b", "#52514e", "#e4e3df"
C_MAIN = "#eb6834"  # 박현준(task ⑤) 색 — 1002 그림과 같음
C_STAIR = "#2a78d6"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def draw_floor(ax, space, floor):
    """바닥 흰색, 벽 진회색, 출구 연회색, 문 아주 연한 회색 (1002 그림과 같은 음영). 3자리 호실 번호 표시."""
    grid = space["floors"][str(floor)]["grid"]
    shade = {0: 0.98, 1: 0.32, 2: 0.78, 3: 0.98, 4: 0.85, 5: 0.92}
    ax.imshow([[shade.get(v, 0.98) for v in row] for row in grid], cmap="gray", vmin=0, vmax=1, interpolation="nearest")
    for r in space["rooms"]:
        rid = r["room_id"]
        if r["floor"] != floor or not (rid[:1].isdigit() and len(rid) == 3):
            continue
        ii = sum(c[0] for c in r["cells"]) / len(r["cells"])
        jj = sum(c[1] for c in r["cells"]) / len(r["cells"])
        ax.text(jj, ii, rid, ha="center", va="center", fontsize=7.5, color=SUB, alpha=0.9)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def stair_boxes(ax, space, floor):
    """계단 칸 묶음 테두리 + 이름"""
    for st in space["stairs"]:
        cells = st["cells"].get(str(floor))
        if not cells:
            continue
        i0, i1 = min(c[0] for c in cells), max(c[0] for c in cells)
        j0, j1 = min(c[1] for c in cells), max(c[1] for c in cells)
        ax.add_patch(Rectangle((j0 - 0.5, i0 - 0.5), j1 - j0 + 1, i1 - i0 + 1, fill=False, ec=C_STAIR, lw=1.4))
        ax.text(j1 + 1.5, i0 - 1, st["stair_id"], fontsize=7.5, color=C_STAIR, va="bottom")


def aset_layer(fire_log, space, floor):
    grid = space["floors"][str(floor)]["grid"]
    a = fire_log["aset"][str(floor)]
    return [[(v if (v is not None and grid[i][j] != 1) else float("nan")) for j, v in enumerate(row)] for i, row in enumerate(a)]


def aset_stats(fire_log, floor):
    vals = [v for row in fire_log["aset"][str(floor)] for v in row if v is not None]
    return len(vals), (min(vals) if vals else None)


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight")
    plt.close(fig)
    print("그림:", OUT / name)


def fig_aset_corr(space):
    """그림 4-1: 계단 앞 복도 발화 — 2층·3층 셀별 ASET"""
    fl = read_json(RES / "corr" / "fire_log.json")
    fig, axes = plt.subplots(2, 1, figsize=(11, 8.4), dpi=170)
    im = None
    for ax, floor in zip(axes, [2, 3]):
        draw_floor(ax, space, floor)
        im = ax.imshow(aset_layer(fl, space, floor), cmap="magma", alpha=0.85, interpolation="nearest", vmin=0, vmax=900)
        stair_boxes(ax, space, floor)
        n, amin = aset_stats(fl, floor)
        if floor == fl["ignition"]["floor"]:
            i, j = fl["ignition"]["cell"]
            ax.plot(j, i, "*", ms=16, color="#ffd23f", mec=INK, mew=0.8)
            title = f"2층 (발화층) — ASET {n:,}칸 · 최소 {amin} s · 감지 {fl['t_detect_s']} s · 경보 {fl['t_alarm_s']} s"
        else:
            title = f"3층 (계단실로 전파) — ASET {n:,}칸 · 최소 {amin} s"
        ax.set_title(title, fontsize=10, color=INK, loc="left")
    cb = fig.colorbar(im, ax=axes, fraction=0.02, pad=0.01)
    cb.set_label("셀별 ASET (s) — 색 없는 칸 = 900 s 동안 위험 없음", color=SUB, fontsize=9)
    fig.suptitle("계단 앞 복도 [28, 57] 발화 — 2·3층 ASET 지도 (fire.py v0.4, 층고 3.5 m [가정값], 수직 1.5 m/s)",
                 x=0.02, ha="left", fontsize=11, color=INK)
    save(fig, "fig4-1_aset_2f3f_corr.png")


def fig_compare():
    """그림 (선택): 발화 위치 3곳 — 생존율과 3층 ASET"""
    rows = []
    for key, name in CASES:
        rs = read_json(RES / key / "result.json")
        fl = read_json(RES / key / "fire_log.json")
        n3, amin3 = aset_stats(fl, 3)
        s = rs["summary"]
        rows.append((name, s["survival_rate"] * 100, s["survived"], s["total"], n3, amin3))

    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), dpi=170, gridspec_kw={"wspace": 0.75})
    names = [r[0] for r in rows]
    y = list(range(len(rows)))[::-1]

    ax = axes[0]
    ax.barh(y, [r[1] for r in rows], color=C_MAIN, height=0.55)
    for yy, r in zip(y, rows):
        ax.text(r[1] + 1, yy, f"{r[1]:.1f}%  ({r[2]}/{r[3]})", va="center", fontsize=9, color=INK)
    ax.set_xlim(0, 135)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_title("생존율", fontsize=10, color=INK, loc="left")

    ax = axes[1]
    ax.barh(y, [r[4] for r in rows], color=C_STAIR, height=0.55)
    for yy, r in zip(y, rows):
        label = f"{r[4]}칸 · 최소 {r[5]} s" if r[4] else "0칸 (위험 없음)"
        ax.text(r[4] + 3, yy, label, va="center", fontsize=9, color=INK)
    ax.set_xlim(0, max(r[4] for r in rows) * 1.6 + 10)
    ax.set_title("3층 ASET 칸 수 (계단실 전파)", fontsize=10, color=INK, loc="left")

    for ax in axes:
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=9, color=INK)
        ax.tick_params(axis="x", colors=SUB, labelsize=8)
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
        for side in ["left", "bottom"]:
            ax.spines[side].set_color(GRID)
    fig.suptitle("발화 위치 3곳 비교 — 941명, 지연 120 s, shortest, seed 42 (3층 칸에서 판정된 미생존은 3곳 모두 0명)",
                 x=0.02, ha="left", fontsize=10.5, color=INK, y=1.04)
    save(fig, "fig4-2_compare_3ignitions.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    space = read_json(EVAC / "output" / "space.json")
    fig_aset_corr(space)
    fig_compare()
