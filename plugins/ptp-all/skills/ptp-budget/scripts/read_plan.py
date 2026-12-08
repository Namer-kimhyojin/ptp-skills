#!/usr/bin/env python3
"""사업계획서 글 뽑기(kordoc 이 못 읽을 때의 대안) + 예산표가 있는 쪽 찾기.

  python read_plan.py 사업계획서.pdf [--out 계획서.txt]

- PDF: PyMuPDF(pymupdf) → pypdf 순으로 있는 것을 쓴다(둘 다 없으면 설치 안내)
- HWPX·DOCX: 표준 라이브러리로 읽는다(HWPX 는 구역마다 한 '쪽')
- HWP(5.x): kordoc 으로 읽거나 한글에서 HWPX·PDF 로 저장한 뒤 다시 실행
출력: '=== page n ===' 으로 나눈 글. 예산표 후보 쪽(천원·백만원 + 예산·사업비·재원)을 알려 준다.
표 칸이 한 줄씩 풀려 나오므로 금액은 줄 순서대로 짝지어 읽고, 합계로 검산한다.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from xlsx_io import run_cli  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _xml_text(xml: str, para_end: str) -> str:
    xml = re.sub(para_end, "\n", xml)
    return html.unescape(re.sub(r"<[^>]+>", "", xml)).strip()


def _pdf(path: Path) -> list[str]:
    try:
        import pymupdf  # type: ignore
    except ImportError:
        try:
            import fitz as pymupdf  # type: ignore  # 옛 이름
        except ImportError:
            pymupdf = None
    if pymupdf is not None:
        with pymupdf.open(str(path)) as d:
            return [p.get_text() for p in d]
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        raise RuntimeError("PDF 글을 뽑을 도구가 없습니다: kordoc 으로 읽거나 'pip install pymupdf' 후 다시 실행") from None
    return [p.extract_text() or "" for p in PdfReader(str(path)).pages]


def extract_text(path: Path) -> list[str]:
    """쪽(또는 구역)마다 글."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _pdf(path)
    if ext == ".hwpx":
        with zipfile.ZipFile(path) as z:
            parts = sorted((n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
                           key=lambda n: int(re.search(r"\d+", n.rsplit("/", 1)[1]).group()))
            return [_xml_text(z.read(n).decode("utf-8"), r"</(?:\w+:)?p>") for n in parts]
    if ext == ".docx":
        with zipfile.ZipFile(path) as z:
            return [_xml_text(z.read("word/document.xml").decode("utf-8"), r"</w:p>")]
    if ext == ".hwp":
        raise ValueError("HWP 는 kordoc 으로 읽거나, 한글에서 HWPX·PDF 로 저장한 뒤 다시 실행하세요")
    raise ValueError(f"읽을 수 없는 형식: {ext} (PDF·HWPX·DOCX)")


def budget_pages(pages: list[str]) -> list[int]:
    """예산표가 있을 법한 쪽 번호(1부터)."""
    return [i for i, t in enumerate(pages, 1)
            if re.search(r"천\s*원|백만\s*원", t) and re.search(r"예산|사업비|재원", t)]


def main() -> None:
    ap = argparse.ArgumentParser(description="사업계획서 글 뽑기")
    ap.add_argument("file")
    ap.add_argument("--out", help="글을 저장할 파일(기본: 화면)")
    a = ap.parse_args()
    try:
        pages = extract_text(Path(a.file))
    except (ValueError, RuntimeError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)
    text = "\n".join(f"=== page {i} ===\n{t}" for i, t in enumerate(pages, 1))
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        print(text)
    print(f"쪽 {len(pages)}개 · 예산표 후보 쪽: {', '.join(map(str, budget_pages(pages))) or '없음'}", file=sys.stderr)


if __name__ == "__main__":
    run_cli(main)
