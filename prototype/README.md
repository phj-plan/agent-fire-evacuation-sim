# 프로토타입 (9/18)

통합 전에 단독으로 만든 화재 확산·생존 판정 프로토타입입니다.

- `fire_sim.py` — 가상 층 격자에서 t² 화재·연기 확산, ASET 지도 계산
- `run_report.py` — 시나리오 실행 후 그림·CSV 생성
- `fig1~3*.png`, `scenario_result.csv` — 실행 결과

실행: prototype 폴더에서 `python run_report.py` → 결과는 `prototype/out/`
