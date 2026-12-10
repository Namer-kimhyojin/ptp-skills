"""받은 생성 이미지를 쓸 곳의 비율·크기에 맞추고, 검수용 축소본을 만든다.

글자를 그리거나 지우지 않는다. 자르기와 크기 조정만 한다.

사용 예:
  python fit_image.py 원본.png --ratio 4:5 --width 1080 --out 게시물_모집.png
  python fit_image.py 원본.png --ratio 16:9 --keep right --out 표지.png
  python fit_image.py 원본.png --check 16:9            # 크기만 확인
결과는 한 줄 JSON으로 출력한다. 잘라 낸 비율이 큰 경우 warning에 적는다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

PREVIEW_WIDTH = 360  # 휴대폰 폭에서 글자가 읽히는지 보는 축소본 폭
TOLERANCE = 0.01     # 비율 차이가 1% 이내면 같은 비율로 본다
CROP_WARN = 0.12     # 한쪽을 12% 넘게 잘라 내면 알린다


def parse_ratio(text: str) -> float:
    try:
        a, b = text.replace("x", ":").replace("×", ":").split(":")
        value = float(a) / float(b)
    except (ValueError, ZeroDivisionError):
        raise SystemExit(f"비율 형식이 잘못됐습니다: {text} (예: 16:9, 4:5)")
    if value <= 0:
        raise SystemExit(f"비율 형식이 잘못됐습니다: {text}")
    return value


def crop_box(w: int, h: int, target: float, keep: str) -> tuple[int, int, int, int]:
    """keep: center | left | right | top | bottom. 남길 쪽을 기준으로 잘라 낸다."""
    current = w / h
    if abs(current - target) / target <= TOLERANCE:
        return (0, 0, w, h)
    if current > target:  # 옆으로 넓다 → 좌우를 자른다
        nw = round(h * target)
        x = {"left": 0, "right": w - nw}.get(keep, (w - nw) // 2)
        return (x, 0, x + nw, h)
    nh = round(w / target)  # 위아래로 길다 → 위아래를 자른다
    y = {"top": 0, "bottom": h - nh}.get(keep, (h - nh) // 2)
    return (0, y, w, y + nh)


def fit(src: Path, ratio: str, out: Path, width: int | None = None, keep: str = "center") -> dict:
    target = parse_ratio(ratio)
    with Image.open(src) as im:
        im.load()
        w, h = im.size
        box = crop_box(w, h, target, keep)
        res = im.crop(box)
        upscale = bool(width and width > res.width)
        if width and width != res.width:
            res = res.resize((width, round(width / target)), Image.LANCZOS)
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.suffix.lower() in (".jpg", ".jpeg") and res.mode in ("RGBA", "P", "LA"):
            res = res.convert("RGB")
        res.save(out)
        preview = out.with_name(out.stem + "_360" + out.suffix)
        pw = min(PREVIEW_WIDTH, res.width)
        res.resize((pw, round(pw * res.height / res.width)), Image.LANCZOS).save(preview)
    cut_w = 1 - (box[2] - box[0]) / w
    cut_h = 1 - (box[3] - box[1]) / h
    warnings = []
    if max(cut_w, cut_h) > CROP_WARN:
        side = "좌우" if cut_w else "위아래"
        warnings.append(f"{side}를 {max(cut_w, cut_h):.0%} 잘라 냈습니다. 글자·주인공이 잘리지 않았는지 확인하세요.")
    if upscale:
        warnings.append("원본보다 크게 늘렸습니다. 흐려졌는지 확인하세요.")
    return {
        "source": str(src), "source_size": [w, h],
        "out": str(out), "out_size": list(res.size),
        "preview": str(preview), "cropped": box != (0, 0, w, h),
        "warnings": warnings,
    }


def check(src: Path, ratio: str) -> dict:
    target = parse_ratio(ratio)
    with Image.open(src) as im:
        w, h = im.size
    diff = abs(w / h - target) / target
    return {"source": str(src), "size": [w, h], "actual_ratio": round(w / h, 4),
            "target_ratio": round(target, 4), "ok": diff <= TOLERANCE}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("src", type=Path)
    p.add_argument("--ratio", help="맞출 비율, 예: 16:9, 4:5, 1:1")
    p.add_argument("--width", type=int, help="최종 가로 픽셀 (예: 1080). 없으면 크기 유지")
    p.add_argument("--keep", default="center", choices=["center", "left", "right", "top", "bottom"],
                   help="자를 때 남길 쪽. 주인공이 오른쪽에 있으면 right")
    p.add_argument("--out", type=Path, help="저장 경로. 없으면 원본 이름_맞춤.png")
    p.add_argument("--check", metavar="RATIO", help="자르지 않고 비율만 확인")
    a = p.parse_args(argv)
    if not a.src.exists():
        print(json.dumps({"error": f"파일이 없습니다: {a.src}"}, ensure_ascii=False))
        return 2
    if a.check:
        r = check(a.src, a.check)
    else:
        if not a.ratio:
            p.error("--ratio 또는 --check 가 필요합니다")
        out = a.out or a.src.with_name(a.src.stem + "_맞춤.png")
        if out.resolve() == a.src.resolve():
            p.error("원본을 덮어쓰지 않습니다. --out 을 다른 이름으로 주세요")
        r = fit(a.src, a.ratio, out, a.width, a.keep)
    print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
