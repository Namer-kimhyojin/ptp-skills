"""기안마다 다르게 적힌 예산계정에서 사업명을 뽑아 하나로 묶는다.

재단운영비 - 일반운영비 - 여비교통비          → 재단운영비
수탁사업 - [사업명] - 직접비 - 여비교통비     → [사업명]
"""
import re
from collections import Counter
from difflib import SequenceMatcher

SEP = r"[\s\-–—_/>:|,·]*"
ORG = '재단운영비'
YEAR = [
    r"[(\[（]?\s*(?:20\d\d|['’‘`]\s*\d\d)\s*(?:년도|년)?\s*[)\]）]?",  # 2026년, (2026), '26년
    r"[(\[（]?(?<!\d)2\d\s*(?:년도|년)[)\]）]?",                       # 26년
    r"[(\[（]?\s*\d+\s*차\s*(?:년도|년)[)\]）]?",                      # 2차년도
]
YEAR_RE = re.compile('|'.join(YEAR))


def _near(a, b, r):
    return SequenceMatcher(None, a, b).ratio() >= r


def split_account(raw, item='여비교통비'):
    """(사업명 또는 재단운영비 또는 None, 마지막 계정이 다르면 그 이름)"""
    s = re.sub(r'\s+', ' ', raw).strip(' -–—_/>:|,.')
    other = None
    # 뒤쪽 계정(비목) 떼기
    m = re.search(r'(?:국내|시내)?\s*(?:여비\s*교통비|교통비|출장비|여비)\s*$', s)
    if m:
        s = s[:m.start()]
    else:
        parts = [p for p in re.split(r'[\-–—_/>]', s) if p.strip()]
        last = parts[-1].strip() if parts else ''
        flat = re.sub(r'\s', '', last)
        if len(parts) > 1 and _near(flat, item, 0.6):
            s = s[:s.rindex(last)]
        elif len(parts) > 1 and re.fullmatch(r'[가-힣]{2,8}비', flat) and not re.fullmatch('직접비|간접비|일반운영비|재단운영비', flat):
            other = last; s = s[:s.rindex(last)]
    while True:
        t = re.sub(SEP + r'(?:직\s*접\s*비|간\s*접\s*비|일반\s*운영비)\s*$', '', s)
        t = re.sub(SEP + r'$', '', t)
        if t == s:
            break
        s = t
    # 앞쪽 구분 떼기
    first = re.sub(r'\s', '', re.split(r'[\-–—_/>]', s)[0]) if s else ''
    if re.match(r'^재단(?:일반)?(?:운영|운용)비?$', first) or (first.startswith('재단') and _near(first, ORG, 0.75)):
        rest = re.sub(r'^[^\-–—_/>]*' + SEP, '', s)
        return (ORG if not rest else None), other
    s = re.sub(r'^(?:국비|지방비)?\s*(?:수\s*탁\s*사업비?|수탁\s*과제|위탁\s*사업비?)' + SEP, '', s)
    return (s.strip() or None), other


def years(name):
    return sorted({re.sub(r"\D", '', m)[-2:] + ('차' if '차' in m else '') for m in YEAR_RE.findall(name)})


def tidy(name):
    """연도 표기와 바깥 괄호·빈칸을 정리한 표시용 이름"""
    s = re.sub(r'\s+', ' ', YEAR_RE.sub(' ', name)).strip(' -–—_/>:|,.')
    s = re.sub(r'^[\[(「『<]\s*([^\[\](){}「」『』<>]*?)\s*[\])」』>]$', r'\1', s)
    s = re.sub(r'\(\s*\)|\[\s*\]', '', s)
    return s.strip() or name.strip()


def key(name):
    """띄어쓰기·기호·연도·끝의 '사업' 유무를 무시한 비교용 이름"""
    k = re.sub(r'[^0-9A-Za-z가-힣]', '', tidy(name)).lower()
    return re.sub(r'사업$', '', k) or k


def alike(a, b):
    """다른 이름이지만 같은 사업일 수 있어 사용자 확인이 필요한 쌍인가"""
    ka, kb = key(a), key(b)
    if ka == kb or ORG in (a, b):
        return False
    short, long = sorted((ka, kb), key=len)
    return (len(short) >= 3 and short in long) or _near(ka, kb, 0.7)


class Budgets:
    def __init__(self, raws, decisions, item, form):
        """raws: {문서번호: 원래 예산계정}, decisions: {사업명 또는 문서번호: 통일할 사업명 | 별개 | 연도통합 | 연도별}"""
        self.item, self.form, self.raw, self.other = item, form, raws, {}
        self.unknown, name = [], {}
        used = set()
        for no, raw in raws.items():
            n, self.other[no] = split_account(raw, item)
            if no in decisions:
                n = decisions[no]; used.add(no)
            name[no] = n
            if not n:
                self.unknown.append(no)
        groups = {}
        for no, n in name.items():
            if n:
                groups.setdefault(ORG if n == ORG else key(n), []).append(no)
        # 대표 이름: 연도를 뺀 표기 중 가장 많이 쓰인 것, 같으면 긴 것
        self.title, self.year_split = {}, set()
        for k, nos in groups.items():
            c = Counter(ORG if k == ORG else tidy(name[no]) for no in nos)
            self.title[k] = max(c, key=lambda x: (c[x], len(x), x))
        by = {}
        for d, v in decisions.items():
            if d in raws:
                continue
            k = ORG if d == ORG else key(d)
            if k not in groups:
                raise SystemExit(f'예산 지정에 없는 사업명: {d}. 있는 사업명: {", ".join(self.title.values())}')
            by[k] = v
        self.pairs = [(a, b) for i, a in enumerate(groups) for b in list(groups)[i + 1:]
                      if alike(self.title[a], self.title[b]) and a not in by and b not in by]
        self.multi_year = []
        for k, nos in groups.items():
            ys = sorted({y for no in nos for y in years(name[no])})
            if len(ys) > 1:
                if by.get(k) == '연도별':
                    self.year_split.add(k)
                elif by.get(k) != '연도통합':
                    self.multi_year.append((k, ys))
        self.name, self.nos = name, groups
        self.final = {}
        pref = {ORG if v == ORG else key(v): v for v in list(by.values()) + [decisions[d] for d in used]
                if v not in ('별개', '연도통합', '연도별')}
        for k, nos in groups.items():
            v = by.get(k)
            t = self.title[k] if v in (None, '별개', '연도통합', '연도별') else v
            for _ in range(5):  # A=B, B=C처럼 이어진 지정
                nk = ORG if t == ORG else key(t)
                nv = by.get(nk)
                if nk == k or nv in (None, '별개', '연도통합', '연도별') or nv == t:
                    break
                t = nv
            t = pref.get(ORG if t == ORG else key(t), t)
            for no in nos:
                y = years(name[no])
                self.final[no] = f'{t}({"·".join(y)})' if k in self.year_split and y else t

    def label(self, no):
        t = self.final[no]
        return self.form['org'] if t == ORG else self.form['project'].replace('{사업명}', t)

    def pending(self):
        return bool(self.unknown or self.pairs or self.multi_year)

    def report(self):
        out = [f'[3] 예산 사업명: {len(set(self.final.values()))}개로 통일 (표기: {self.form["project"]})']
        by = {}
        for no, t in self.final.items():
            by.setdefault(t, []).append(no)
        for t, nos in by.items():
            c = Counter(self.raw[no] for no in nos)
            out.append(f'- {t} ({len(nos)}건) ← ' + ' / '.join(f'"{r}" {n}건' for r, n in c.items()))
        out.append(f'[3-1] 같은 사업인지 확인 필요: {len(self.pairs)}쌍')
        for a, b in self.pairs:
            out.append(f'- "{self.title[a]}" {len(self.nos[a])}건({", ".join(self.nos[a][:3])}) ↔ "{self.title[b]}" {len(self.nos[b])}건({", ".join(self.nos[b][:3])})')
        out.append(f'[3-2] 한 사업에 연도가 여럿: {len(self.multi_year)}건')
        for k, ys in self.multi_year:
            out.append(f'- "{self.title[k]}": {", ".join(ys)}')
        out.append(f'[3-3] 사업명을 알 수 없음: {len(self.unknown)}건')
        for no in self.unknown:
            out.append(f'- {no}: "{self.raw[no] or "(빈칸)"}"')
        return '\n'.join(out)
