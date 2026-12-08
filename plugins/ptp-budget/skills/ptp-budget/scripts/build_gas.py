#!/usr/bin/env python3
"""구글 시트 메뉴 스크립트 묶기: google/lib.js + sheets.js + gas.js + sidebar.html (+ 사업 정보) → 붙여넣기용 한 파일.

  python build_gas.py 사업비메뉴.gs          # 사업 정보 없이(이미 만든 시트에 메뉴만 다시 붙일 때)
  사업 정보를 넣은 스크립트는 init_workbook.py google 이 만든다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

GOOGLE = Path(__file__).resolve().parent.parent / "google"
HEAD = ("// ptp-budget 사업비 메뉴 (자동 생성 — 고치지 말고 스킬에서 다시 만드세요)\n"
        "// 붙여넣기: 빈 구글 시트 > 확장 프로그램 > Apps Script > Code.gs 내용을 모두 지우고 이 파일 전체를 붙여넣은 뒤 저장\n")


def _js(value) -> str:
    """JSON → JS 리터럴(줄 구분 문자 U+2028·U+2029 도 안전하게)."""
    return json.dumps(value, ensure_ascii=False).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def bundle(project: dict | None = None) -> str:
    html = (GOOGLE / "sidebar.html").read_text(encoding="utf-8")
    parts = [HEAD] + [(GOOGLE / f).read_text(encoding="utf-8") for f in ("lib.js", "sheets.js", "gas.js")]
    parts.append(f"var SIDEBAR_HTML = {_js(html)};\n")
    if project is not None:
        parts.append(f"// 사업 정보: '사업비 > 처음 설정'이 이 값으로 시트를 만든다\nvar PROJECT = {_js(project)};\n")
    return "\n".join(parts)


def write(path: Path, project: dict | None = None) -> Path:
    path = Path(path)
    path.write_text(bundle(project), encoding="utf-8")
    return path


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    print(write(Path(sys.argv[1])))
