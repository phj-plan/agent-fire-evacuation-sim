"""
task ③ 사람 이동 — 표준 v1.0
이 파일의 함수 이름·인자·반환 형식은 바꾸지 않는다. (변경은 부록 K 절차)
내부 구현(보조 함수, 클래스, 모듈 고유 상수 추가 등)은 자유.
"""

from common import config  # noqa: F401 (구현 시 사용)


def plan_routes(space, people, fire_log, scenario):
    """사람마다 출구까지의 경로(셀 순서)를 정한다.

    입력
      space    : space dict (부록 E-2)
      people   : people dict (부록 E-3)
      fire_log : fire_log dict (부록 E-4) — aset_aware에서 aset, t_alarm_s 사용
      scenario : scenario dict (부록 E-1) — exit_strategy, fixed_exit_id 사용
    반환
      routes dict — 부록 E-5 규격
    규칙 (부록 E-5)
      - 이동: 8방향, 대각선은 양옆 두 셀이 모두 이동 가능할 때만, 계단은 바로 위·아래 층
      - 목적지: type이 'door'인 출구만 (완강기 제외)
      - shortest   : 이동 시간 최소 (속도 WALK_SPEED_MPS, 계단 한 번 STAIR_TIME_PER_FLOOR_S)
      - aset_aware : 부록 E-5의 위험 비용식 사용
      - fixed      : fixed_exit_id로만. 도달 불가면 exit_id null, 다른 출구로 대체하지 않음
    """
    raise NotImplementedError("task ③ 구현 전")
