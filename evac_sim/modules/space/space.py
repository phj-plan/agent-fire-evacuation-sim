"""
task ① 공간 표현 — 표준 v1.0
이 파일의 함수 이름·인자·반환 형식은 바꾸지 않는다. (변경은 부록 K 절차)
내부 구현(보조 함수, 클래스, 모듈 고유 상수 추가 등)은 자유.
"""

from common import config  # noqa: F401 (구현 시 사용)


def build_space(data_dir):
    """층별 대피도 자료를 격자 공간으로 변환한다.

    입력
      data_dir : 원본 자료 폴더 경로 (config.DATA_DIR). 대피도 사진·실측 치수 등
    반환
      space dict — 부록 E-2 규격
    규칙
      - 모든 층의 원점(0, 0)은 건물 외벽 좌상단의 같은 지점
      - 계단 셀은 grid 값 3, 연결되는 층마다 같은 [i, j]
      - 외부 출구(door)는 grid 값 2, 완강기(rescue)는 4, 실 출입문은 5
    """
    raise NotImplementedError("task ① 구현 전")
