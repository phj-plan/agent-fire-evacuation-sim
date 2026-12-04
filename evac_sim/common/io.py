"""JSON 읽기·쓰기 공통 함수. 모든 모듈과 main.py는 파일 입출력에 이 함수만 사용한다."""

import json
from pathlib import Path


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        # ensure_ascii=False: 한글을 그대로 저장, separators: 파일 크기 절약
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
