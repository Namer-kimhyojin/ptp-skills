#!/usr/bin/env python3
"""구글 시트 메뉴 스크립트 묶기: google/lib.js + gas.js + sidebar.html → 붙여넣기용 한 파일.

  python build_gas.py 사업비메뉴.gs
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

GOOGLE = Path(__file__).resolve().parent.parent / "google"
HEAD = ("// ptp-budget 사업비 메뉴 (자동 생성 — 고치지 말고 스킬에서 다시 만드세요)\n"
        "// 붙여넣기: 시트 > 확장 프로그램 > Apps Script > Code.gs 내용을 모두 지우고 이 파일 전체를 붙여넣은 뒤 저장\n")


def bundle() -> str:
    html = (GOOGLE / "sidebar.html").read_text(encoding="utf-8")
    lit = json.dumps(html, ensure_ascii=False).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    parts = [HEAD,
             (GOOGLE / "lib.js").read_text(encoding="utf-8"),
             (GOOGLE / "gas.js").read_text(encoding="utf-8"),
             f"var SIDEBAR_HTML = {lit};\n"]
    return "\n".join(parts)


def write(path: Path) -> Path:
    path = Path(path)
    path.write_text(bundle(), encoding="utf-8")
    return path


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    print(write(Path(sys.argv[1])))
