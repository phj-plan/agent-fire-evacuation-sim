"""환경 점검 — 실행: 프로젝트 폴더에서  python check_env.py"""

import sys
from importlib.metadata import version, PackageNotFoundError

REQUIRED = ["numpy", "pandas", "openpyxl", "networkx", "matplotlib"]


def main():
    ok = True
    py = sys.version.split()[0]
    if sys.version_info[:2] == (3, 12):
        print(f"[O] Python {py}")
    else:
        print(f"[X] Python {py} -> 3.12 필요")
        ok = False
    for name in REQUIRED:
        try:
            print(f"[O] {name} {version(name)}")
        except PackageNotFoundError:
            print(f"[X] {name} 미설치")
            ok = False
    print("환경 OK" if ok else "환경 확인 필요")


if __name__ == "__main__":
    main()
