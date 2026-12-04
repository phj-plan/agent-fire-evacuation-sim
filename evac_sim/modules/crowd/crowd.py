"""
task ④ 군중·병목 — 표준 v1.0
이 파일의 함수 이름·인자·반환 형식은 바꾸지 않는다. (변경은 부록 K 절차)
내부 구현(보조 함수, 클래스, 모듈 고유 상수 추가 등)은 자유.
"""

from common import config  # noqa: F401 (구현 시 사용)


def simulate_crowd(space, people, routes, fire_log, scenario):
    """경로를 따라 시간별 위치를 계산한다. 사람끼리의 밀림·병목을 반영한다.

    입력
      space    : space dict (부록 E-2)
      people   : people dict (부록 E-3) — speed_mps, reaction_delay_s 사용
      routes   : routes dict (부록 E-5)
      fire_log : fire_log dict (부록 E-4) — t_alarm_s 사용
      scenario : scenario dict (부록 E-1) — duration_s 사용
    반환
      trajectory dict — 부록 E-6 규격
    규칙 (부록 E-6)
      - 이동 시작 start_move_t = t_alarm_s + reaction_delay_s, 그 전에는 시작 셀에 제자리
      - routes의 셀 순서를 따라가며 경로를 벗어나지 않는다. 병목 처리 방식(Social Force, CA 등)은 자유
      - 혼잡(셀 인원 제한 등)은 이동 중인 사람끼리만 적용. 대기 중·출구 없음(exit_id null)인 사람은
        통과를 막지 않는다
      - 계단 한 층 이동: 출발 계단 셀에 들어간 뒤 STAIR_TIME_PER_FLOOR_S 동안 계단실 안에 있는 것으로 보고,
        그동안 위치는 출발 계단 셀로 기록하되 셀 점유로 세지 않는다(여러 명 가능). 끝나면 도착 층 같은 셀
      - 출구 셀에 도착하면 그 시각(초 올림)이 exit_t이며 즉시 건물 밖으로 나가 셀을 비운다
      - exit_id가 null인 사람은 끝까지 시작 셀에 머묾 (exit_t null)
      - 내부 계산 간격은 자유(예: 0.1 s), 기록은 DT_S(1 s) 간격. 좌표는 셀 정수만 기록해도 됨
    """
    raise NotImplementedError("task ④ 구현 전")
