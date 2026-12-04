"""
공통 상수 — 개발 환경 및 협업 표준 v1.0
이 파일은 팀 합의 없이 수정하지 않는다. 값을 바꾸면 모든 모듈 결과가 바뀐다.
"""

from pathlib import Path

SPEC_VERSION = "1.0"  # 데이터 규격 버전. 모든 출력 JSON의 "version"에 넣는다.

# ---------------- 공간·시간 단위 ----------------
CELL_SIZE_M = 0.5  # 격자 한 칸 크기 (m)
DT_S = 1  # 시뮬레이션 시간 간격 (s)
DURATION_S = 900  # 기본 시뮬레이션 길이 (s) = 15분
LOG_INTERVAL_S = 5  # 뷰어용 로그 기록 간격 (s)
SEED = 42  # 난수 고정값 (random.seed / numpy 시드에 사용)

# ---------------- 건물 ----------------
FLOORS = [-1, 0, 1, 2, 3]  # 지하 식당, 로비층(LO2A), 1, 2, 3층 (5층 제외) — 11/5 팀원 A 제안 반영 [팀 합의 필요]
FLOOR_HEIGHT_M = 3.5  # 층고 (m) — 뷰어 표시용 [가정값]

# ---------------- 격자 셀 코드 ----------------
CELL_FLOOR = 0  # 이동 가능한 바닥 (복도, 실내)
CELL_WALL = 1  # 벽·기둥 (이동 불가)
CELL_EXIT = 2  # 건물 밖으로 나가는 출구
CELL_STAIR = 3  # 계단 (층간 이동)
CELL_RESCUE = 4  # 완강기 설치 위치
CELL_DOOR = 5  # 실 출입문 (이동 가능)
WALKABLE = [CELL_FLOOR, CELL_EXIT, CELL_STAIR, CELL_RESCUE, CELL_DOOR]

# ---------------- 사람 ----------------
WALK_SPEED_MPS = 1.2  # 기본 보행 속도 (m/s)
STAIR_TIME_PER_FLOOR_S = 15  # 계단으로 한 층 이동하는 시간 (s) [가정값]

# 에이전트 상태 코드 (trajectory, sim_log 공통)
STATE_WAIT = 0  # 대피 시작 전 (제자리)
STATE_MOVE = 1  # 대피 이동 중
STATE_EXITED = 2  # 탈출 완료
STATE_DEAD = 3  # 미생존 판정

# ---------------- 경로 탐색 (exit_strategy = "aset_aware", 부록 E-5 비용식) ----------------
ASET_MARGIN_S = 60  # 이 여유시간(s)보다 ASET에 가까워지면 위험 비용 부과 [가정값]
ASET_RISK_WEIGHT = 4  # 여유 부족 1 s당 추가 비용(s) [가정값]

# ---------------- 화재 판정 ----------------
SMOKE_MIN = 0.05  # 이 값 미만의 연기 농도는 로그에 기록하지 않음

# ---------------- 경로 ----------------
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
SAMPLE_DIR = ROOT / "common" / "sample_data"
