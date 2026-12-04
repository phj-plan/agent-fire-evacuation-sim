# 🔥 죽헌정보관 화재 대피 시뮬레이션 — 화재 확산·생존 판정 모듈

> 에이전트 기반 화재 대피 시뮬레이션에서 **불과 연기가 언제 어디까지 퍼지는지(fire.py)**, 그리고 **사람이 그 전에 빠져나갔는지(judge.py)** 를 계산하는 모듈

*A fire spread and survival judgment module for an agent-based fire evacuation simulator — it builds a cell-wise ASET map from a t² fire and cellular-automata smoke spread, and judges an evacuee as surviving only if every cell on the route is reached before its ASET.*

📄 **2026 한국정보기술학회 추계종합학술대회 논문 발표 (2026.11.26.)** — 「에이전트 기반 화재 대피 시뮬레이션을 위한 화재 확산 및 생존 판정 모듈 개발 연구」 · [📑 논문 PDF](docs/paper/fire-spread-survival-judgment-module.pdf)

> 논문은 프로젝트 중간 성과이며, 논문 이후에도 12월까지 모델을 확장했습니다.

### 🗓️ 진행 과정

| 시기 | 단계 | 내 작업 |
|---|---|---|
| 05.19 | 프로젝트 시작 | 3인 팀 구성, 6개 모듈 분담 |
| 09.18 | 프로토타입 | 가상 층에서 t² 화재·연기 확산·ASET 지도·생존 판정 ([`prototype/`](prototype/)) |
| 09.29 | 공통 규격 | 모듈 간 JSON 규격·검사기·샘플 데이터, 팀원 모듈 빈 틀 |
| 10.01 ~ 10.02 | 모듈화 | 프로토타입을 규격에 맞춰 fire v0.2 · judge v0.3으로 이전 |
| ~ 10.30 | **📄 논문 작성** | 가상 층 200명 시나리오 결과 정리 (아래 ①) |
| 11.13 | 층간 연기 전파 | 계단실을 따라 위층으로 연기 전파 (fire v0.4), 3인 모듈 통합 |
| 11.26 | **🎤 학술대회 발표** | 2026 한국정보기술학회 추계종합학술대회 논문 발표 |
| 12.04 | 연기 보완 · 최종 통합 | 수평 속도·아래층 전파·λ 민감도 (v0.5), 성장 등급 4종 (v0.6) (아래 ②) |

| 모듈 | 하는 일 | 제작 | 이 저장소 |
|---|---|---|---|
| 🔥 재난 확산 (fire) | t² 화재 성장, 연기 확산, 셀별 ASET 지도 | **직접 제작** | ✅ [`evac_sim/modules/fire/`](evac_sim/modules/fire/) |
| ⚖️ 생존 판정 (judge) | 경로가 ASET보다 먼저 끝나는지 판정 | **직접 제작** | ✅ [`evac_sim/modules/fire/`](evac_sim/modules/fire/) |
| 🧩 데이터 규격·통합 실행 | 모듈 간 데이터 규격, 규격 검사 함수 7종, main.py | **직접 제작** | ✅ [`evac_sim/common/`](evac_sim/common/) · [`main.py`](evac_sim/main.py) |
| 🏢 공간 표현 · 👥 사람 생성 | 평면도 격자화, 시간표 기반 재실자 배치 | 팀원 A | 빈 틀만 |
| 🚶 사람 이동 · 🧑‍🤝‍🧑 군중 | 출구 경로, 병목·혼잡 | 팀원 B | 빈 틀만 |

---

## 🔀 전체 흐름

```mermaid
flowchart LR
    S["🏢 공간 표현<br/>space"] --> P["👥 사람 생성<br/>people"]
    S --> F
    P --> R
    F["🔥 재난 확산<br/>fire.py<br/>ASET 지도"] --> R["🚶 경로 계획<br/>movement"]
    R --> C["🧑‍🤝‍🧑 군중 이동<br/>crowd<br/>trajectory"]
    C --> J["⚖️ 생존 판정<br/>judge.py"]
    F --> J
    J --> O["📊 result.json<br/>생존율 · 최대 RSET"]
    classDef mine fill:#eb6834,color:#fff,stroke:#b84a1f
    class F,J,O mine
```

주황색이 직접 만든 부분입니다. `main.py`가 이 순서로 각 모듈을 실행하고, 단계마다 `validate.py`로 JSON 규격을 검사합니다. 팀원 모듈이 없으면 그 단계는 샘플 데이터로 대신합니다.

## 🔥 내가 만든 것

### 재난 확산 — `fire.py` (v0.6)

- **화재 성장:** t² 화재, 성장 등급 4종 (NFPA 72 Annex B의 α: slow 0.00293 · medium 0.01172 · fast 0.0469 · ultrafast 0.1876 kW/s²)
- **연기 확산:** 셀 오토마타 방식, 수평 선단 속도 0.5 m/s
- **층간 전파:** 계단실을 따라 위층 1.5 m/s, 아래층 0.3 m/s [가정값]
- **결과:** 셀마다 "여기에 머무르면 위험해지는 시각"(ASET)을 담은 지도

### 생존 판정 — `judge.py` (v0.3)

- 사람이 지나간 **경로 위 모든 셀을 그 셀의 ASET보다 먼저 통과해야 생존**으로 봄 (표준 부록 E-7)

### 데이터 규격·통합 실행 — `common/`, `main.py`

- 6개 모듈(공간 → 사람 → 화재 → 경로 → 군중 → 판정) 사이의 **데이터 규격(표준 부록 E)** 과 규격 검사 함수 7종(`validate.py`)
- `main.py`는 단계마다 규격을 검사하고, 아직 없는 모듈은 샘플 데이터로 대신해 끝까지 실행합니다
- 팀원 모듈 자리에 **함수 규격만 정한 빈 틀(stub)** 을 만들어 3명이 동시에 개발할 수 있게 했습니다

### 🧮 핵심 수식

- 화재 성장: Q(t) = α t² (α는 `ALPHA_BY_GROWTH`, 상한 `Q_MAX_KW` 3,000 kW)
- 셀별 연기 증가율: k = K0 · exp(−d / λ), K0 = 0.005, λ = 8 m [가정값] (d = 벽을 우회한 발화점까지 거리)
- 연기 농도 누적: s ← s + k · min(Q / Q_ref, 1) · (1 − s) · Δt, 온도 T = 20 + 150 · s [가정값], 가시거리 V = 1 / s
- ASET: 셀이 온도 60 °C 초과 또는 가시거리 5 m 미만을 처음 넘은 시각
- 판정: 경로 위 모든 셀에서 통과 시각 t < 그 셀의 ASET이고 출구에 도착하면 생존

👉 값과 수식의 근거: [`docs/`](docs/) (층간 연기 전파 · 연기 보완 · 경보 고장 비교 · 향후 계획)

## 📊 주요 결과

### ① 논문 단계 — 가상 층 200명 시나리오 (~10/30)

| 피난 개시 지연 | 최단 출구 | 출구 A 고정 | 출구 B 고정 |
|---|:---:|:---:|:---:|
| 60 s | **97.5%** | 97.5% | 97.5% |
| 120 s | **60.5%** | 70.0% | 10.5% |
| 180 s | 50.0% | 50.0% | 0.0% |

- 피난 개시 지연이 60 s에서 120 s로 늘자 생존율이 **97.5%에서 60.5%** 로 떨어졌습니다. 한 층 안의 이동 시간은 최대 약 15 s뿐이고, RSET의 대부분을 감지·경보·피난 개시 지연이 차지하기 때문입니다.
- 지연 120 s에서는 출구 A 고정(70.0%)이 최단 출구(60.5%)보다 생존율이 높았습니다. 가까운 출구 B로 가는 경로가 화재실 앞 복도를 지나기 때문입니다. 경로에 따라 생존 여부가 달라지는 것을 셀 단위 판정으로 확인했습니다.

> 출처: 학술대회 논문 표 1 「피난 개시 지연·출구 전략별 생존율」 · [📑 논문 PDF](docs/paper/fire-spread-survival-judgment-module.pdf)

### ② 논문 이후 — 죽헌정보관 통합 시뮬레이션 (11~12월)

논문 이후 층간 연기 전파·연기 보완을 더해 실제 건물 3인 통합 환경으로 확장한 결과입니다. 팀 통합 환경(875명, 화요일 13:20)에서 fire v0.5로 얻은 결과입니다. v0.6은 성장 등급만 추가했고, 기본 등급(fast) 결과는 v0.5와 같습니다.

| 발화점 | 생존 | 최대 RSET |
|---|---|---|
| 2층 206호 | **92.7%** (811/875) | 587 s |
| 2층 계단 앞 복도 | **63.3%** (554/875) | 590 s |
| 지하1층 식당 (12:20, 221명) | **82.8%** (183/221) | 523 s |

| 연기 증가 길이 λ (206호) | 8 m (채택) | 12 m | 20 m |
|---|:---:|:---:|:---:|
| 생존 | 92.7% | 83.3% | 49.8% |

| 화재 성장 등급 (206호) | slow | medium | fast (기본) | ultrafast |
|---|:---:|:---:|:---:|:---:|
| 생존 | 99.9% | 96.5% | 92.7% | 89.7% |

> 출처: 1204 프로젝트 보고서 4장 v1.1. 팀 통합 환경에서 얻은 값이라 이 저장소만으로는 재현할 수 없습니다(팀원 모듈·실제 데이터 없음).
> 위 수치는 팀원 군중 모듈 v0.4 기준입니다. 최종 통합본(군중 모듈 v0.5)에서는 206호 87.8%(768/875, 최대 RSET 517 s), 지하1층 식당 87.3%(193/221)입니다.

**통합 실행 예시** — 발화점 3곳의 판정 결과 화면

<img src="docs/figures/integrated_run_examples.png" width="800">

**실제 시뮬레이션 화면** — 최종 통합본(군중 모듈 v0.5), 2층 206호 발화 · 화 13:20 · 생존 87.8% (768/875)

| t = 150 s | t = 300 s | t = 450 s |
|:---:|:---:|:---:|
| <img src="docs/figures/viewer_2f_206_t150.png" width="260"> | <img src="docs/figures/viewer_2f_206_t300.png" width="260"> | <img src="docs/figures/viewer_2f_206_t450.png" width="260"> |

> 2층 화면. 발화 지점(206호) 주변의 회색·검은 칸이 연기, 파란 선이 이동 경로입니다. 3D 뷰어는 팀원 A가 만들었고, 화면에 보이는 연기·화염과 생존 판정은 이 모듈(fire.py·judge.py)의 결과입니다.

| λ 민감도 | 층별 연기 확산 (206호) | 발화점 3곳 비교 |
|:---:|:---:|:---:|
| <img src="docs/figures/lambda_sensitivity.png" width="260"> | <img src="docs/figures/smoke_by_floor_206.png" width="260"> | <img src="docs/figures/vertical_compare_3ignitions.png" width="260"> |

<details><summary>복도 발화 시 2·3층 ASET 지도</summary>

<img src="docs/figures/vertical_aset_2f3f_corridor.png" width="600">

</details>

## 🧪 프로토타입과 분석

- [`prototype/`](prototype/) — 통합 전에 단독으로 만든 화재·판정 프로토타입 (2026.09.18)

| 연기 확산 | ASET 지도 | 생존 결과 |
|:---:|:---:|:---:|
| <img src="prototype/fig1_spread_snapshots.png" width="260"> | <img src="prototype/fig2_aset_map.png" width="260"> | <img src="prototype/fig3_survival.png" width="260"> |

- [`experiments/`](experiments/) — 층간 전파(11/13) · 연기 보완(12/04) · 2층 경로 위험 분석 스크립트 (팀 통합 환경에서 실행)

## ▶️ 실행 방법

Python 3.12 권장 (3.10 이상에서 테스트 통과) · numpy · pandas · networkx · matplotlib · openpyxl

```bash
cd evac_sim
pip install -r requirements.txt
python -m modules.fire.test_fire     # 통과: 성장 등급 4종 실행 · 감지 시각 {...}
python -m modules.fire.test_judge    # 통과: 사람별 결과 샘플과 일치 ...
python main.py                       # 팀원 모듈 자리는 샘플로 대신해 연결만 확인
```

확인 결과(Python 3.12): `test_fire`·`test_judge` 모두 통과했고, `main.py`는 끝까지 실행됩니다(`200명 · 생존 80% · 최대 RSET 236 s`). 이 수치는 **연결 확인용이라 의미가 없습니다.**

## 📐 설계 원칙

- 값과 수식은 **근거 보고서로 먼저 정한 뒤** 구현합니다
- 근거가 확인되지 않은 값은 코드와 문서에 `[가정값]`으로 표시합니다
- 결과 수치는 실행 결과 파일에 있는 값만 인용합니다
- 모듈 사이의 함수 이름·인자·반환 형식은 고정하고, 단계마다 `validate.py`로 검사합니다

## ⚠️ 한계

- λ(8 m)는 문헌 근거가 없는 [가정값]인데, 값에 따라 생존율이 49.8~92.7%로 달라집니다
- 아래층 전파 속도 0.3 m/s와 층고 3.5 m는 [가정값]입니다
- 발화층이 연기로 채워지는 과정(연기층 강하)은 반영하지 않았습니다

> 출처: 1204 프로젝트 보고서 6장 v1.1 · [`docs/04_향후계획_1204.md`](docs/04_향후계획_1204.md)

---

## 프로젝트 안내

| 항목 | 내용 |
|---|---|
| 프로젝트 | 죽헌정보관 화재 대피 시뮬레이션 |
| 대상 | 건양대학교 메디컬캠퍼스 죽헌정보관 |
| 팀 | 건양대 SW동아리 **LoGrow** 3인 팀 |
| 기간 | 2026.05.19 ~ 12.04 |
| 담당 | **재난 확산·생존 판정, 데이터 규격·통합 실행** — 직접 제작 |
| 팀원 | 팀원 A — 공간 표현·사람 생성 · 팀원 B — 사람 이동·군중 (이 저장소에 코드 없음) |
| 발표 | 2026 한국정보기술학회 추계종합학술대회 (2026.11.26.) — 「에이전트 기반 화재 대피 시뮬레이션을 위한 화재 확산 및 생존 판정 모듈 개발 연구」 · [📑 논문 PDF](docs/paper/fire-spread-survival-judgment-module.pdf) |

## 저장소 구조

```
├── README.md
├── evac_sim/
│   ├── main.py             # 단계별 규격 검사가 있는 통합 실행
│   ├── common/             # JSON 규격 · 검사기 · 샘플 데이터
│   └── modules/
│       ├── fire/           # fire.py · judge.py · 테스트 · CHANGELOG (직접 제작)
│       └── space/ people/ movement/ crowd/   # 팀원 담당 자리 (빈 틀)
├── prototype/              # 9/18 단독 프로토타입과 그림
├── experiments/            # 층간 전파 · 연기 보완 · 경로 위험 분석 스크립트
└── docs/                   # 근거 보고서 3편 · 향후 계획 · figures/ · paper/ (발표 논문 PDF)
```
