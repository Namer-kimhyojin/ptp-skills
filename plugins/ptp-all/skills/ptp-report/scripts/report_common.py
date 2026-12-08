"""보고서 생성기 공통: 내용 파일 읽기, 블록 정규화, 쪽 나누기.

내용 파일(content.py)에 둘 이름
  KEY      HTML 임시저장 키. 새 판을 낼 때마다 버전을 올린다(예: 'report-xxx-v2').
  TITLE    제목 상자 문구
  SUMMARY  보고 요지 [('1)', '**(표지)** 본문'), ...]
  BLOCKS   본문 블록 목록(아래)
  ORG      조직도 데이터(('org', ...) 블록을 쓸 때만)

블록
  ('page',)                                   새 쪽
  ('h1', '1.', '추진 배경')                    1단계
  ('h2', '가.', '사업 개요')                   2단계
  ('h3', '1)', '**(표지)** 본문')              3단계
  ('h4', '본문')                               4단계(◦ 자동)
  ('note', '본문')                             주석(※ 자동)
  ('table', 표제목, 열비율, 정렬, 머리줄, 행들[, 옵션])
        정렬은 열마다 C/L/R 한 글자. 옵션 {'unit': '(단위: 억 원)', 'total': True, 'roomy': True}
        roomy=True는 쪽 채움용 넉넉한 표(셀 여백 확대)
  ('flow', 표제목, [(단계명, 한 줄 설명, 담당), ...])
  ('org', 표제목)                              ORG 데이터로 조직도 표
  ('attach', '붙임 1', '붙임 제목')             새 쪽에서 붙임 시작
  ('ref', 표제목, 열비율, 정렬, 머리줄, 행들, [주석들][, 옵션])   점선 【 참고 】 상자 안의 표

셀 안 줄바꿈은 '\\n', 굵게는 '**…**'.
"""
import importlib.util
import re
import sys
from pathlib import Path

LEVELS = ('h1', 'h2', 'h3', 'h4', 'note')
AUTO_NUM = {'h4': '◦', 'note': '※'}


def load_content(path):
    path = Path(path).resolve()
    spec = importlib.util.spec_from_file_location('report_content', path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(mod)
    for name in ('KEY', 'TITLE', 'SUMMARY', 'BLOCKS'):
        if not hasattr(mod, name):
            raise SystemExit('내용 파일에 %s가 없습니다: %s' % (name, path))
    return mod


def norm(block):
    """블록을 (종류, 값...) 표준형으로. 문단은 ('p', 종류, 번호, 본문)."""
    k = block[0]
    if k in LEVELS:
        if len(block) == 2:
            return ('p', k, AUTO_NUM.get(k, ''), block[1])
        return ('p', k, block[1], block[2])
    return block


def pages(content):
    """[{'attach': None|(라벨, 제목), 'blocks': [...]}] — 첫 쪽에 제목 상자·보고 요지가 붙는다."""
    out = [{'attach': None, 'blocks': []}]
    for b in content.BLOCKS:
        b = norm(b)
        if b[0] == 'page':
            out.append({'attach': None, 'blocks': []})
        elif b[0] == 'attach':
            out.append({'attach': (b[1], b[2]), 'blocks': []})
        else:
            out[-1]['blocks'].append(b)
    return out


def table_parts(b):
    """'table'·'ref' 블록에서 (제목, 비율, 정렬, 머리줄, 행들, 주석들, 옵션)."""
    if b[0] == 'table':
        _, ttl, ratio, align, head, rows = b[:6]
        opt = b[6] if len(b) > 6 else {}
        notes = []
    else:
        _, ttl, ratio, align, head, rows, notes = b[:7]
        opt = b[7] if len(b) > 7 else {}
    if len(ratio) != len(align) or len(ratio) != len(head):
        raise SystemExit('표 "%s": 열비율·정렬·머리줄 열 수가 다릅니다' % ttl)
    for r in rows:
        if len(r) != len(head):
            raise SystemExit('표 "%s": 행 %r의 칸 수가 머리줄과 다릅니다' % (ttl, r))
    return ttl, ratio, align, head, rows, notes, opt


def split_bold(text):
    """'a **b** c' → [('a ', False), ('b', True), (' c', False)]"""
    return [(part, i % 2 == 1) for i, part in enumerate(re.split(r'\*\*', text)) if part]


def plain(text):
    return re.sub(r'\*\*', '', text)
