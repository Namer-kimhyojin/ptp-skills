#!/usr/bin/env python3
"""재단 자체 예산계정 기준: 사업 세세목마다 재단계정을 정할 때 쓰는 목록.

기준 파일은 사용자 PC 에 둔다(기관 내부 문서라 스킬 저장소에 넣지 않는다).
  {"계정": [{"이름": "회의행사비", "설명": "사업관련 회의·행사 개최 경비 …"}, …]}
setup.json "계정기준" 에 그 파일 경로(또는 같은 모양의 목록)를 적는다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def norm(name) -> str:
    """띄어쓰기·문장부호만 다른 이름은 같은 것으로 본다."""
    return re.sub(r"[\s·‧.,/()\-]", "", str(name or ""))


def load(src) -> list[dict]:
    """경로 또는 목록 → [{"이름", "설명"}]. 못 읽으면 ValueError."""
    if isinstance(src, (list, dict)):
        data = src
    elif not isinstance(src, (str, Path)):
        raise ValueError(f"파일 경로나 목록이 아님 ({src!r})")
    else:
        try:
            data = json.loads(Path(src).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise ValueError(f"{src}: {e}") from None
    if isinstance(data, dict):
        data = data.get("계정")
    if not isinstance(data, list) or not data:
        raise ValueError('{"계정": [{"이름": …, "설명": …}]} 모양이 아님')
    out = []
    for x in data:
        name = x.get("이름") if isinstance(x, dict) else x
        if not str(name or "").strip():
            raise ValueError("이름이 빈 계정이 있음")
        out.append({"이름": str(name).strip(), "설명": str(x.get("설명") or "") if isinstance(x, dict) else ""})
    return out


def _bigrams(text: str) -> set[str]:
    out = set()
    for w in re.findall(r"\w+", str(text or "")):
        out |= {w[i:i + 2] for i in range(len(w) - 1)}
    return out


def suggest(세세목: str, std: list[dict], n: int = 2) -> list[str]:
    """세세목과 계정 이름·설명이 겹치는 두 글자 묶음이 많은 순(하나도 안 겹치면 뺌)."""
    want = _bigrams(세세목)
    scored = [(len(want & _bigrams(x["이름"] + " " + x["설명"])), i, x["이름"]) for i, x in enumerate(std)]
    return [name for s, _, name in sorted(scored, key=lambda t: (-t[0], t[1])) if s > 0][:n]
