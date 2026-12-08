"""공용 함수: 금액·날짜 변환, 자료 읽기 (표준 라이브러리만 사용)"""
import os, re, sys, json, datetime as dt

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except Exception:
        pass
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMS_DIR = os.path.join(BASE, 'assets', 'forms')


def load(name):
    with open(os.path.join(BASE, 'data', name), encoding='utf-8') as f:
        return json.load(f)


# --- 근무일: 토·일요일과 data/holidays.json의 공휴일을 뺀 날 ---
_HOL = None


def holidays():
    """(공휴일 {date: 이름}, 표 시작일, 표 끝일). 표가 없으면 주말만 본다."""
    global _HOL
    if _HOL is None:
        try:
            h = load('holidays.json')
            _HOL = ({dt.date.fromisoformat(k): v for k, v in h['날짜'].items()}, dt.date.fromisoformat(h['시작']), dt.date.fromisoformat(h['끝']))
        except (OSError, KeyError, ValueError):
            _HOL = ({}, dt.date.max, dt.date.min)
    return _HOL


def holiday_name(d):
    return holidays()[0].get(d)


def is_work(d):
    return d.weekday() < 5 and d not in holidays()[0]


def next_work(d, step=1):
    """d가 쉬는 날이면 다음(step=-1이면 앞) 근무일"""
    while not is_work(d):
        d += dt.timedelta(step)
    return d


def add_work(d, n):
    """d 다음 날부터 세어 n번째 근무일"""
    while n > 0:
        d += dt.timedelta(1)
        n -= is_work(d)
    return d


def outside(*ds):
    """공휴일 표의 기간 밖 날짜가 있으면 True(그 날짜는 주말만 반영됨)"""
    _, a, b = holidays()
    return any(d is not None and not a <= d <= b for d in ds)


def holiday_note():
    _, a, b = holidays()
    return f'공휴일은 {a}~{b} 표를 반영(임시공휴일·선거일은 따로 확인)' if a <= b else '공휴일 표가 없어 주말만 반영'


def to_int(v):
    """'22,000,000원' '2천2백만원' '2,200만원' 22000000 -> int"""
    if isinstance(v, bool) or v is None or v == '':
        return None
    if isinstance(v, (int, float)):
        return int(v)
    s = re.sub(r'[\s,원금]', '', str(v))
    if re.fullmatch(r'-?\d+(\.0+)?', s):
        return int(float(s))
    m = re.fullmatch(r'(?:(\d+(?:\.\d+)?)억)?(?:(.+?)만)?(\d+)?', s)
    if m and any(m.groups()):
        total = int(round(float(m[1]) * 10 ** 8)) if m[1] else 0
        if m[2]:
            t, rest = 0, m[2]
            for u, k in (('천', 1000), ('백', 100), ('십', 10)):
                if u in rest:
                    a, rest = rest.split(u, 1)
                    t += (float(a) if a else 1) * k
            t += float(rest) if rest else 0
            total += int(round(t * 10 ** 4))
        return total + (int(m[3]) if m[3] else 0)
    raise ValueError(f'금액을 읽을 수 없음: {v!r}')


def han(n):
    """22000000 -> 이천이백만, 10001 -> 일만일"""
    n = int(n)
    if n == 0:
        return '영'
    if n < 0:
        raise ValueError('음수 금액')
    d, out, units = '일이삼사오육칠팔구', '', ['', '만', '억', '조']
    parts = []
    while n:
        parts.append(n % 10000)
        n //= 10000
    for i in range(len(parts) - 1, -1, -1):
        p = parts[i]
        if not p:
            continue
        for u, k in (('천', 1000), ('백', 100), ('십', 10), ('', 1)):
            q = p // k
            p %= k
            if q:
                out += d[q - 1] + u
        out += units[i]
    return out


def to_date(v):
    if v in (None, ''):
        return None
    if isinstance(v, dt.date):
        return v
    m = re.fullmatch(r'\s*(\d{4})\D+(\d{1,2})\D+(\d{1,2})\D*', str(v))
    if not m:
        m = re.fullmatch(r'\s*(\d{4})(\d{2})(\d{2})\s*', str(v))
    if not m:
        raise ValueError(f'날짜를 읽을 수 없음(예: 2026-12-03): {v!r}')
    return dt.date(int(m[1]), int(m[2]), int(m[3]))


def split_vat(total, vat='과세'):
    """계약금액(합계) -> (공급가액, 부가세, 나누어떨어지는지)"""
    total = int(total)
    if vat in ('면세', '영세'):
        return total, 0, True
    supply = int((total * 10 + 5) // 11)  # 원 단위 반올림
    return supply, total - supply, total % 11 == 0
