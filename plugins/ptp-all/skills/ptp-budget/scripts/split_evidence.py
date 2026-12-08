#!/usr/bin/env python3
"""한 증빙에 입금 받는 주체가 여럿이면 행마다 그 행의 쪽만 담은 PDF 를 만든다(원본은 그대로).

  python split_evidence.py items.json            pages 가 있는 항목마다 나눈 파일을 만들고 file 을 바꿔 적는다

items.json 항목에 "pages": [3, 1] (1부터 센 쪽 번호, 적은 순서대로 담음)를 적는다.
  - 나눈 파일: items.json 옆 '분리/<items 파일 이름>/' 폴더(묶음마다 따로, 경로는 절대 경로로 적음). 항목에 "원본"(나누기 전 파일)을 남겨, 다시 돌려도 원본에서 나눈다
  - 예: 수당 7명 + 원천징수 1건이 한 PDF → 8행, 행마다 [지급 결재문 쪽, 본인 승낙서 쪽] 처럼
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _mupdf():
    try:
        import pymupdf  # type: ignore
        return pymupdf
    except ImportError:
        try:
            import fitz  # type: ignore  # 옛 이름
            return fitz
        except ImportError:
            return None


NO_TOOL = "PDF 를 나눌 도구가 없습니다: 'pip install pymupdf' 또는 'pip install pypdf' 후 다시 실행"


def page_count(path: Path) -> int:
    m = _mupdf()
    if m is not None:
        with m.open(str(path)) as d:
            return d.page_count
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        raise RuntimeError(NO_TOOL) from None
    return len(PdfReader(str(path)).pages)


def write_pages(src: Path, pages: list[int], dst: Path) -> None:
    """src 의 pages(1부터)를 그 순서대로 dst 에 담는다."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    m = _mupdf()
    if m is not None:
        with m.open(str(src)) as d, m.open() as out:
            for p in pages:
                out.insert_pdf(d, from_page=p - 1, to_page=p - 1)
            out.save(str(dst))
        return
    try:
        from pypdf import PdfReader, PdfWriter  # type: ignore
    except ImportError:
        raise RuntimeError(NO_TOOL) from None
    r, w = PdfReader(str(src)), PdfWriter()
    for p in pages:
        w.add_page(r.pages[p - 1])
    with open(dst, "wb") as f:
        w.write(f)


def _safe(s: str) -> str:
    return re.sub(r'[\\/:*?"<>|\s]+', "", str(s or ""))[:20] or "지급처"


def _runs(pages: list[int]) -> str:
    """[8, 9, 10, 11, 1] → '8-11_1' (이어진 쪽은 범위로, 파일 이름이 길어지지 않게)"""
    out, i = [], 0
    while i < len(pages):
        j = i
        while j + 1 < len(pages) and pages[j + 1] == pages[j] + 1:
            j += 1
        out.append(str(pages[i]) if i == j else f"{pages[i]}-{pages[j]}")
        i = j + 1
    return "_".join(out)


def split_items(items: list[dict], out_dir: Path) -> list[dict]:
    """pages 가 있는 항목: 원본에서 그 쪽만 담은 파일을 만들고 file 을 그 파일로, 원본은 '원본'에 둔다."""
    out = []
    for i, it in enumerate(items, 1):
        if not it.get("pages"):
            out.append(it)
            continue
        src = Path(it.get("원본") or it["file"])
        if src.suffix.lower() != ".pdf":
            raise ValueError(f"#{i} {src.name}: 쪽 나누기는 PDF 만 됩니다")
        n = page_count(src)
        pages = it["pages"]
        bad = [p for p in pages if not isinstance(p, int) or isinstance(p, bool) or not 1 <= p <= n]
        if bad:
            raise ValueError(f"#{i} {src.name}: {bad[0]}쪽은 없습니다(1~{n}쪽)")
        dst = Path(out_dir) / f"{i:02d}_{_safe(it.get('지급처'))}_{_runs(pages)}.pdf"
        write_pages(src, pages, dst)
        out.append({**it, "file": str(dst.resolve()), "원본": str(src)})
    return out


def main() -> None:
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    p = Path(sys.argv[1]).resolve()  # 나눈 파일 경로를 절대 경로로 적는다(어느 폴더에서 돌려도 다음 단계가 찾게)
    items = json.loads(p.read_text(encoding="utf-8"))
    for it in items:
        for k in ("file", "원본"):
            if it.get(k) and not Path(it[k]).is_absolute():
                it[k] = str((p.parent / it[k]).resolve())
    out = p.parent / "분리" / p.stem  # items 파일마다 따로: 같은 폴더의 다른 묶음 증빙을 덮어쓰지 않게
    try:
        res = split_items(items, out)
    except (ValueError, RuntimeError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)
    p.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(1 for x in res if x.get("pages"))
    print(f"나눈 파일 {n}개: {out}")


if __name__ == "__main__":
    main()
