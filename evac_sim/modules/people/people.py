"""
task ② 사람 생성·배치 — 표준 v1.0
이 파일의 함수 이름·인자·반환 형식은 바꾸지 않는다. (변경은 부록 K 절차)
내부 구현(보조 함수, 클래스, 모듈 고유 상수 추가 등)은 자유.
"""

from common import config  # noqa: F401 (구현 시 사용)


def generate_people(space, scenario, timetable_path, cafeteria_path):
    """시나리오의 요일·시각에 건물에 있는 사람을 만들어 배치한다.

    입력
      space          : space dict (부록 E-2)
      scenario       : scenario dict (부록 E-1) — day, clock, reaction_delay_s, seed 사용
      timetable_path : 수업 시간표 CSV 경로 (부록 E-9)
      cafeteria_path : 식당 이용 인원 CSV 경로 (부록 E-9)
    반환
      people dict — 부록 E-3 규격
    규칙 (부록 E-3)
      - 배치 셀은 바닥 셀(grid 0)만, 한 셀에 한 명
      - 복도 셀 = 바닥 셀 중 어떤 room의 cells에도 속하지 않는 셀
      - 수업 중(start <= clock < end): 학생 students명 + 교수 1 + 조교 1을 그 실 cells에 무작위 배치
      - 수업 직후(end <= clock < end + 10분): 같은 인원을 그 실 출입문에서 가까운 복도 셀부터 배치
        (가까움 = 부록 E-5 이동 규칙 기준 이동 거리, 같으면 (i, j) 오름차순)
      - 실 셀이 모자라면 남는 인원도 출입문에서 가까운 복도 셀부터 배치, 그래도 모자라면 ValueError
      - 식당 운영 중(start <= clock < end): 해당 행 diners 합계를 type이 cafeteria인 실 cells에 무작위 배치
        (cafeteria 실이 없으면 경고 print 후 식당 인원 생략)
      - timetable의 room_id가 space에 없으면 경고 print 후 그 행 생략
      - agent_id 순서: 수업 중 → 수업 직후 → 식당, 각각 CSV 행 순서, 한 수업 안에서는 교수, 조교, 학생 순
      - speed_mps는 config.WALK_SPEED_MPS, reaction_delay_s는 scenario 값 (페르소나로 바꾸면 README에 근거)
      - CSV는 encoding="utf-8-sig"로 읽고 room_id는 문자열로 읽는다 (예: pandas dtype={"room_id": str})
    """
    raise NotImplementedError("task ② 구현 전")
