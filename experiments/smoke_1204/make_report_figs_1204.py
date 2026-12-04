"""연기 보완(1204) 보고서 그림 — 결과 파일에서만 읽는다.
그림 4-1: 206호 발화 900 s 층별 연기 칸 비율 (sweep.json: v0.4 / v0.5 λ 8 m)
그림 4-2: λ 민감도 — 층별 생존 (out_v04, out_v05l8, out_v05l12, out_v05l20)
출력: 02_보고서/초안_1204_연기보완/보고서_그림_1204/"""
import json, collections
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "02_보고서" / "초안_1204_연기보완" / "보고서_그림_1204"
OUT.mkdir(parents=True, exist_ok=True)
for fam in ["AppleGothic", "Apple SD Gothic Neo", "NanumGothic", "Malgun Gothic", "Noto Sans CJK KR", "Noto Sans CJK JP"]:
    if any(fam == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = fam
        break
plt.rcParams["axes.unicode_minus"] = False
INK, SUB, GRID = "#0b0b0b", "#52514e", "#e4e3df"
C_OLD, C_NEW = "#b9b7b0", "#eb6834"
FN = {"-1": "지하1층", "0": "로비층", "1": "1층", "2": "2층\n(발화층)", "3": "3층"}

def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)

# 그림 4-1
rows = json.load(open(HERE / "sweep.json", encoding="utf-8"))
pick = {r["tag"]: r for r in rows if r["ign"] == "206호"}
old, new = pick["v0.4"]["smoke900"], pick["v0.5 λ8"]["smoke900"]
keys = ["-1", "0", "1", "2", "3"]
fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
x = range(len(keys)); w = 0.38
b1 = ax.bar([i - w / 2 for i in x], [old[k] for k in keys], w, color=C_OLD, label="v0.4 (수평 0.3 m/s, 위층만)")
b2 = ax.bar([i + w / 2 for i in x], [new[k] for k in keys], w, color=C_NEW, label="v0.5 (수평 0.5 m/s, 위·아래층)")
for bars in (b1, b2):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, f"{b.get_height():.1f}", ha="center", fontsize=7.5, color=INK)
ax.set_xticks(list(x)); ax.set_xticklabels([FN[k] for k in keys], fontsize=9)
ax.set_ylabel("연기 칸 비율 (%)", fontsize=9); ax.set_ylim(0, 68); style(ax)
ax.legend(frameon=False, fontsize=8, loc="upper left")
ax.set_title("206호 [54, 32] 발화 · 900 s 층별 연기 칸 비율 (농도 ≥ 0.05)", fontsize=10, color=INK, loc="left")
fig.tight_layout(); fig.savefig(OUT / "fig4-1_smoke_by_floor_206.png"); plt.close(fig)

# 그림 4-2
cases = [("out_v04", "v0.4\n(λ 8 m)"), ("out_v05l8", "v0.5\nλ 8 m (채택)"), ("out_v05l12", "v0.5\nλ 12 m"), ("out_v05l20", "v0.5\nλ 20 m")]
floors = [0, 1, 2, 3]; FC = {0: "#d9d7d0", 1: "#b9b7b0", 2: "#eb6834", 3: "#8a8880"}
fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=200)
for ci, (d, lab) in enumerate(cases):
    P = json.load(open(HERE / d / "people.json")); R = json.load(open(HERE / d / "result.json"))
    fl = {a["agent_id"]: a["floor"] for a in P["agents"]}
    c = collections.Counter(fl[r["agent_id"]] for r in R["agents"] if r["survived"])
    bottom = 0
    for f in floors:
        ax.bar(ci, c[f], 0.55, bottom=bottom, color=FC[f], label=(FN[str(f)].replace("\n", " ") if ci == 0 else None), edgecolor="white", linewidth=0.6)
        bottom += c[f]
    s = R["summary"]
    ax.text(ci, bottom + 12, f"{s['survived']}/{s['total']}\n{s['survival_rate']*100:.1f}%", ha="center", fontsize=8, color=INK)
ax.set_xticks(range(len(cases))); ax.set_xticklabels([c[1] for c in cases], fontsize=8.5)
ax.set_ylabel("생존 인원 (명)", fontsize=9); ax.set_ylim(0, 1000); style(ax)
ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper right")
ax.set_title("λ(농도 증가율 감쇠 거리) 민감도 · 206호 발화 · 875명", fontsize=10, color=INK, loc="left")
fig.tight_layout(); fig.savefig(OUT / "fig4-2_lambda_sensitivity.png"); plt.close(fig)
print("저장:", OUT)
