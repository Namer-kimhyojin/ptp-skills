#!/usr/bin/env python
"""재단 공식 양식 채우기
  python fill_form.py list                          양식 목록
  python fill_form.py fields bill                   채울 항목
  python fill_form.py fill bill done --data 값.json --out 결과폴더 [--force]
값이 없는 칸은 원본 자리표시를 그대로 둔다. 원본 문구·서식은 바꾸지 않는다."""
import argparse, html, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ptp_common import load, to_int, to_date, han, split_vat, FORMS_DIR, json

TRE = re.compile(r'(<hp:t(?=[\s/>])[^>]*?)/>|(<hp:t(?=[\s/>])[^>]*?>)(.*?)(</hp:t>)', re.S)
TOK = re.compile(r'\{([^{}|]+)(?:\|(\w+))?\}')
BLANK = {'d': '0000년 00월 00일', 'p': '0000. 00. 00.', 'q': '0000.00.00.', 'ym': '0000.00.', 'n': '000,000', 'won': '금000,000원',
         'wonk': '금000,000원(금○○○원, 부가세 포함)', 'wonh': '금000,000원(금○○○원)', 'wonh0': '금000,000원(금○○○원)'}


KNOWN = {'구분', '계약방법', '수신', '조치', '과세', '행', '인건비', '재료비', '목적물', '물품구분', '재원', '업체구분', '하자보증률', '선금률', '일반관리비상한', '단가부가세포함', '기초',
         '일반관리비율', '이윤율', '손해보험료율'}


class Stop(Exception):
    pass


def fmt(v, f):
    if f in ('d', 'p', 'q', 'ym'):
        x = to_date(v)
        return {'d': f'{x.year}년 {x.month:02d}월 {x.day:02d}일', 'p': f'{x.year}. {x.month:02d}. {x.day:02d}.',
                'q': f'{x.year}.{x.month:02d}.{x.day:02d}.', 'ym': f'{x.year}.{x.month:02d}.'}[f]
    if f:
        n = to_int(v)
        return {'n': f'{n:,}', 'won': f'금{n:,}원', 'wonk': f'금{n:,}원 (금{han(n)}원, 부가세 포함)',
                'wonh': f'금{n:,}원 (금{han(n)}원)', 'wonh0': f'금{n:,}원(금{han(n)}원)'}[f]
    if isinstance(v, float):
        return f'{v:g}'
    if isinstance(v, int):
        return f'{v:,}'
    return re.sub(r'\s*\n\s*', ' ', str(v)).strip()


def num(d, k):
    v = d.get(k)
    return None if v in (None, '') else to_int(v)


# ---------------- 계산 ----------------
def pct(a, b):
    return f'{a / b * 100:.2f}%' if b else ''


def rate(d, key, default, cap_form, cap_law, name, warn):
    r = d.get(key)
    if r in (None, ''):
        r = default
        warn.append(f'{name} 요율을 {r}%로 계산했습니다(값이 없어 기본값 사용).')
    r = float(str(r).replace('%', ''))
    if cap_law is not None and r > cap_law:
        raise Stop(f'{name} {r:g}%는 시행규칙 제8조 상한 {cap_law:g}%를 넘습니다.')
    if cap_form is not None and r > cap_form:
        warn.append(f'{name} {r:g}%는 재단 양식의 표시({cap_form:g}% 이내)를 넘습니다. 재무회계팀 확인이 필요합니다.')
    return r


def cost(d, kind, warn):
    g = {k: to_int(v) for k, v in (d.get('금액') or {}).items() if v not in (None, '')}
    if not g:
        return
    S = {
        'mat': ['직접재료비', '간접재료비'], 'lab': ['직접노무비', '간접노무비'],
    }
    out = dict(g)
    calc_keys = {'재료비소계', '노무비소계', '경비소계', '경비', '인건비', '일반관리비', '이윤', '총원가', '공사손해보험료', '부가가치세', '총계'}
    if kind in ('work', 'make'):
        mat = sum(g.get(k, 0) for k in S['mat']) - abs(g.get('작업설부산물', 0))
        lab = sum(g.get(k, 0) for k in S['lab'])
        exp_items = {k: v for k, v in g.items() if k not in S['mat'] + S['lab'] + ['작업설부산물'] and k not in calc_keys}
        exp = sum(exp_items.values())
        if kind == 'work':
            ga = rate(d, '일반관리비율', 8, 8, 8, '일반관리비', warn)
            pr = rate(d, '이윤율', 15, 15, 15, '이윤', warn)
            if ga > 6:
                warn.append(f'공사 일반관리비 {ga:g}%: 양식 표시는 6% 이내지만 재단은 8%를 적용합니다(2026-12-11 현행화).')
        else:
            cap = float(d.get('일반관리비상한', 14))
            ga = rate(d, '일반관리비율', 6, 11, cap, '일반관리비', warn)
            pr = rate(d, '이윤율', 25, 25, 25, '이윤', warn)
            if pr > 10:
                warn.append(f'제조 이윤 {pr:g}%: 양식 표시는 10% 이내지만 재단은 25%를 적용합니다(2026-12-11 현행화).')
        gaa = int((mat + lab + exp) * ga / 100 + 1e-6)
        excl = g.get('기술료', 0) + g.get('외주가공비', 0)
        if excl:
            warn.append('이윤은 기술료·외주가공비를 뺀 금액을 기준으로 계산했습니다(예정가격 작성기준의 이윤 산정 방식). 양식 산식과 다르면 확인하세요.')
        pra = int((lab + exp - excl + gaa) * pr / 100 + 1e-6)
        tot = mat + lab + exp + gaa + pra
        out.update({'재료비소계': mat, '노무비소계': lab, '경비소계': exp, '일반관리비': gaa, '이윤': pra, '총원가': tot})
        ins = 0
        if kind == 'work' and d.get('손해보험료율') not in (None, ''):
            ins = int(tot * float(str(d['손해보험료율']).replace('%', '')) / 100 + 1e-6)
            out['공사손해보험료'] = ins
        d['일반관리비율'], d['이윤율'] = f'{ga:g}', f'{pr:g}'
        base = tot + ins
    else:
        people = ['책임연구원', '연구원', '연구보조원', '보조원']
        exps = ['여비', '유인물비', '전산처리비', '시약연구용재료비', '회의비', '임차료', '교통통신비', '감가상각비']
        lab = sum(g.get(k, 0) for k in people) or g.get('인건비', 0)
        exp = sum(g.get(k, 0) for k in exps) or g.get('경비', 0)
        ga = rate(d, '일반관리비율', 6, 6, float(d.get('일반관리비상한', 10)), '일반관리비', warn)
        pr = rate(d, '이윤율', 10, 10, 10, '이윤', warn)
        gaa = int((lab + exp) * ga / 100 + 1e-6)
        pra = int((lab + exp + gaa) * pr / 100 + 1e-6)
        tot = lab + exp + gaa + pra
        out.update({'인건비': lab, '경비': exp, '일반관리비': gaa, '이윤': pra, '총원가': tot})
        d['일반관리비율'], d['이윤율'] = f'{ga:g}', f'{pr:g}'
        base = tot
    vat = 0 if d.get('과세') in ('면세', '영세') else base // 10
    out.update({'부가가치세': vat, '총계': base + vat})
    d['금액'] = out
    rt = {k: pct(v, tot) for k, v in out.items() if k not in ('부가가치세', '총계', '공사손해보험료')}
    d['구성비'] = {**rt, **(d.get('구성비') or {})}
    warn.append('구성비는 총원가를 100%로 계산했습니다.')


def items(d, rows, kind):
    L = d.get('행') or []
    if len(L) > rows:
        raise Stop(f'품목이 {len(L)}개인데 이 양식의 표는 {rows}줄입니다. 별지로 나누거나 한글에서 줄을 추가하세요.')
    sums = {}
    for i, r in enumerate(L, 1):
        q = r.get('수량')
        if kind == 'work_detail':
            for u, a in (('자재단가', '자재비'), ('노무단가', '노무비')):
                if r.get(u) not in (None, '') and q not in (None, '') and r.get(a) in (None, ''):
                    r[a] = round(to_int(r[u]) * float(q))
            if r.get('금액') in (None, ''):
                r['금액'] = (to_int(r.get('자재비')) or 0) + (to_int(r.get('노무비')) or 0)
            keys = ('자재비', '노무비', '금액')
        else:
            if r.get('단가') not in (None, '') and q not in (None, ''):
                calc = round(to_int(r['단가']) * float(str(q).replace(',', '')))
                if r.get('금액') not in (None, '') and to_int(r['금액']) != calc:
                    raise Stop(f'{i}번째 품목의 금액 {to_int(r["금액"]):,}원이 단가×수량 {calc:,}원과 다릅니다.')
                r['금액'] = calc
            keys = ('금액',)
        for k in keys:
            if r.get(k) not in (None, ''):
                r[k] = to_int(r[k])
                sums[k] = sums.get(k, 0) + r[k]
        for k in ('단가', '자재단가', '노무단가'):
            if r.get(k) not in (None, ''):
                r[k] = to_int(r[k])
        for k, v in r.items():
            d[f'행{i}.{k}'] = v
    if not L:
        return
    tot = d.setdefault('합계', {})
    for k, v in sums.items():
        tot.setdefault(k, v)
    if kind == 'goods':
        s = sums.get('금액', 0)
        if d.get('단가부가세포함'):
            sup, vat, _ = split_vat(s, d.get('과세', '과세'))
        else:
            sup, vat = s, 0 if d.get('과세') in ('면세', '영세') else s // 10
        tot.update({'공급가액': sup, '부가세': vat, '총계': sup + vat})


def audit(d, warn):
    """일상감사 서식: 목록 값을 칸 번호로 나누고 예산 합계를 맞춰 본다"""
    d.setdefault('수신', '감사팀장') if d else None
    m = d.get('계약방법')
    if isinstance(m, (str, list)):
        d['계약방법'] = m = {k: '예' for k in ([m] if isinstance(m, str) else m)}
    if m and '일반경쟁' in m:
        warn.append('이 서식에는 일반경쟁입찰 칸이 없습니다. 전자결재 화면에서 일반경쟁입찰을 체크하세요.')
    for key, n in (('개요', 5), ('쟁점', 3), ('첨부', 4)):
        v = d.get(key) or []
        v = [v] if isinstance(v, str) else v
        for i, x in enumerate(v[:n - 1] + ['\n'.join(v[n - 1:])] if len(v) >= n else v, 1):
            d[f'{key}{i}'] = x
    rows = d.get('조치') or []     # 서식의 본문 칸은 한 행이라 모든 항목을 거기에 차례로 적는다
    for k, mark in (('항목', '{}. '), ('의견', '({}) '), ('조치', '({}) ')):
        if rows:
            d[k + '칸'] = '\n\n'.join(('' if n == 1 else mark.format(n)) + str(r.get(k, '')) for n, r in enumerate(rows, 1))
    d.pop('조치', None)
    b = d.get('예산') or {}
    if b.get('합계') not in (None, ''):
        total = to_int(b['합계'])
        if d.get('금회집행액') not in (None, '') and to_int(d['금회집행액']) != total:
            warn.append(f'예산구성 합계({total:,}천원)와 금회집행액이 다릅니다.')
        parts = sum(to_int(v) for k, v in b.items() if k != '합계' and v not in (None, '', '-'))
        if parts and parts != total:
            warn.append(f'예산구성의 재원별 합({parts:,}천원)이 합계({total:,}천원)와 다릅니다.')


def calc(form, d, warn):
    kind = form.get('calc')
    if kind == 'audit':
        return audit(d, warn)
    amt = num(d, '계약금액')
    if amt is not None:
        sup, vat, exact = split_vat(amt, d.get('과세', '과세'))
        if not d.get('공급가액'):
            d['공급가액'], d['부가세'] = sup, vat
            if not exact:
                warn.append(f'계약금액 {amt:,}원이 1.1로 나누어떨어지지 않아 공급가액을 {sup:,}원, 부가세를 {vat:,}원으로 반올림했습니다.')
        elif to_int(d['공급가액']) + (num(d, '부가세') or 0) != amt:
            raise Stop('공급가액과 부가세의 합이 계약금액과 다릅니다.')
    if kind in ('work', 'make', 'service'):
        cost(d, kind, warn)
    elif kind in ('work_detail', 'items', 'goods'):
        items(d, form['rows'], kind)
    elif kind == 'print' and d.get('금액'):
        g = {k: to_int(v) for k, v in d['금액'].items()}
        base = sum(v for k, v in g.items() if k in ('용지대', '전자조판편집료', '필름출력비', '인쇄판비', '인쇄비', '제본비', '기타'))
        ga = float(str(d.get('일반관리비율', 0)).replace('%', ''))
        pr = float(str(d.get('이윤율', 0)).replace('%', ''))
        if ga > 14 or pr > 25:
            raise Stop('일반관리비 14%, 이윤 25% 상한을 넘습니다.')
        gaa = int(base * ga / 100 + 1e-6)
        pra = int((base + gaa) * pr / 100 + 1e-6)
        s = base + gaa + pra
        vat = 0 if d.get('과세') in ('면세', '영세') else s // 10
        g.update({'계': base, '소계': base + gaa, '합계': s, '공급가액': s, '부가가치세': vat, '총계': s + vat})
        if ga:
            g['일반관리비'] = gaa
        if pr:
            g['이윤'] = pra
        d['금액'] = g
        if not ga and not pr:
            warn.append('일반관리비·이윤 없이 계산했습니다. 양식 주석은 인쇄비란에 산출금액을 적고 부가세만 더하도록 합니다.')
    elif kind == 'advance' and amt:
        if d.get('선금액') in (None, '') and d.get('선금률') not in (None, ''):
            d['선금액'] = int(amt * float(d['선금률']) / 100)
        if d.get('선금액') not in (None, ''):
            a = to_int(d['선금액'])
            r = a / amt * 100
            d['선금률'] = f'{r:.2f}'.rstrip('0').rstrip('.')
            if r > 80:
                raise Stop(f'선금률 {r:.1f}%는 80%를 넘습니다.')
            if r > 70:
                warn.append(f'선금률 {r:.1f}%: 70%를 넘으려면 재단이 필요하다고 인정해야 합니다(최대 80%).')
        if d.get('목적물') == '물품' and d.get('물품구분') != '제조':
            warn.append('물품 구매(제조 아님)는 선금 지급 대상이 아닙니다.')
        if amt and d.get('재원') == '국고보조금':
            warn.append('국고보조금 사업은 교부기관 지침의 선금 조건을 함께 확인하세요.')
    elif kind == 'advance_plan':
        tot = d.setdefault('합계', {})
        for nm, n in (('인건비', 3), ('재료비', 1)):
            L = d.get(nm) or []
            if len(L) > n:
                raise Stop(f'{nm} 항목이 {len(L)}개인데 양식은 {n}줄입니다.')
            s = 0
            for i, r in enumerate(L, 1):
                if r.get('금액') in (None, '') and r.get('단가') and r.get('수량'):
                    r['금액'] = round(to_int(r['단가']) * float(r['수량']))
                for k in ('단가', '금액'):
                    if r.get(k) not in (None, ''):
                        r[k] = to_int(r[k])
                s += r.get('금액') or 0
                for k, v in r.items():
                    d[f'{nm}{i}.{k}'] = v
            if L:
                tot[nm] = s
        if tot and '총계' not in tot:
            s = tot.get('인건비', 0) + tot.get('재료비', 0)
            v = 0 if d.get('과세') in ('면세', '영세') else s // 10
            tot.update({'부가세': v, '총계': s + v})
        if tot.get('총계') and num(d, '선금액') and tot['총계'] != num(d, '선금액'):
            warn.append(f'사용계획 합계 {tot["총계"]:,}원이 선금 신청액 {num(d, "선금액"):,}원과 다릅니다.')
    elif kind == 'defect' and amt:
        sup = num(d, '공급가액') or amt
        if sup >= 30_000_000:
            warn.append('추정가격 3천만원 이상이면 각서가 아니라 하자보수보증증권을 받습니다(붙임1).')
        if d.get('하자보증금') in (None, ''):
            r = d.get('하자보증률')
            if r in (None, ''):
                warn.append('하자보증률이 없어 하자보수보증금을 비웠습니다(시행규칙 제70조: 물품제조 3%, 구매·수리·용역 2%, 공사는 공종별 2~5%).')
            else:
                d['하자보증금'] = int(amt * float(str(r).replace('%', '')) / 100 + 1e-6)
        a, b = to_date(d.get('하자시작')), to_date(d.get('하자종료'))
        if a and b and (b - a).days >= 729:
            warn.append('하자담보책임기간이 2년 이상이면 증권으로 받습니다(붙임1).')


def check_dates(fid, d, warn):
    g = {k: to_date(d.get(k)) for k in ('계약일', '계약시작', '계약종료', '착수일', '완료일', '검사완료일', '제출일', '작성일', '하자시작', '하자종료', '검사일')}
    err = []
    if g['계약시작'] and g['계약종료'] and g['계약시작'] > g['계약종료']:
        err.append('계약 시작일이 종료일보다 늦습니다.')
    if g['계약일'] and g['착수일'] and g['착수일'] < g['계약일']:
        warn.append('착수일이 계약일보다 빠릅니다.')
    if g['완료일'] and g['검사완료일'] and g['검사완료일'] < g['완료일']:
        err.append('검사완료일이 완료일보다 빠릅니다.')
    if fid in ('done', 'work_done', 'delivery_done', 'bill', 'defect') and g['검사완료일'] and g['제출일'] and g['제출일'] < g['검사완료일']:
        err.append('제출일이 검사조서 결재 완료일보다 빠릅니다. 완료계·준공계·납품완료계·대금청구서·하자 각서는 결재 완료 이후 날짜로 적습니다.')
    if fid in ('done', 'work_done', 'delivery_done', 'bill') and g['제출일'] and not g['검사완료일']:
        warn.append('검사조서 결재 완료일(검사완료일)이 없어 날짜 선후를 확인하지 못했습니다.')
    if g['완료일'] and g['계약종료'] and g['완료일'] > g['계약종료']:
        days = (g['완료일'] - g['계약종료']).days
        warn.append(f'완료일이 계약종료일보다 {days}일 늦습니다. 지연배상금 대상인지 확인하세요(1일당 공사 0.5/1000, 물품 제조·구매 0.8/1000, 용역 등 1.3/1000).')
    if fid in ('done_inspect', 'work_inspect', 'delivery') and g['검사완료일'] and g['제출일'] and g['제출일'] >= g['검사완료일']:
        warn.append('검사 요청 서류의 제출일이 검사조서 결재일과 같거나 늦습니다. 검사 전 날짜인지 확인하세요.')
    if d.get('계좌') and fid in ('bill', 'accept_goods', 'accept_work') and not re.search('[(（]|예금주', str(d['계좌'])):
        warn.append('계좌에 예금주가 없습니다. "은행 계좌번호 (예금주)" 형식으로 적습니다.')
    if fid == 'bill':
        a, b = num(d, '청구금액'), num(d, '계약금액')
        if a and b and a > b:
            err.append('청구금액이 계약금액보다 큽니다.')
        if a and b and num(d, '선금액') and a + num(d, '선금액') > b:
            err.append('선금과 청구금액의 합이 계약금액보다 큽니다.')
        if b and not a:
            warn.append('청구금액이 없어 비웠습니다. 선금·기성금이 있으면 뺀 금액을 적으세요.')
    return err


def flatten(d):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            for kk, vv in v.items():
                out[f'{k}.{kk}'] = vv
        elif not isinstance(v, list):
            out[k] = v
    return out


def render(fid, form, d):
    """-> (섹션 XML 치환 목록, 비어 있는 항목)"""
    f = flatten(d)
    has = lambda k: f.get(k) not in (None, '')
    example = fid == 'lease'
    anyval = any(has(k) for t in form['targets'] for k, _ in TOK.findall(t['new']) if not k.startswith('@'))
    edits, missing = [], []
    for t in form['targets']:
        cond = t.get('if')
        if cond and any(str(f.get(k, '')) != v for k, v in cond.items()):
            continue
        toks = TOK.findall(t['new'])
        keys = [k for k, _ in toks if not k.startswith('@')]
        ats = [k for k, _ in toks if k.startswith('@')]
        present = [k for k in keys if has(k)]
        missing += [k for k in keys if not has(k) and not re.match(r'(행\d|비고\.|구성비\.|내역\.|금액\.|합계\.|인건비\d|재료비\d|개요\d|쟁점\d|첨부\d|항목칸|의견칸|조치칸)', k)]
        if keys and not present and not ats and not example:
            continue
        if not keys and ats == ['@삭제'] and not anyval:
            continue

        def sub(m):
            k, ft = m[1], m[2]
            if k == '@삭제':
                return ''
            if k == '@빈칸':
                return '(     )'
            if k in ('@예시', '@수의사유'):
                return ''
            if k == '@체크.용역':
                return '[√] 용역' if f.get('목적물') == '용역' else '[  ] 용역'
            if k == '@체크.법인':
                return '√' if f.get('업체구분') == '법인' else '  '
            if has(k) and ft in ('lines', 'br'):
                return ('<hp:lineBreak/>   - ' if ft == 'lines' else '<hp:lineBreak/>').join(html.escape(x, quote=False) for x in str(f[k]).split('\n'))
            if has(k):
                return html.escape(fmt(f[k], ft), quote=False)
            return BLANK.get(ft, '' if '@수의사유' in ats else '○○○')
        edits.append((t['spans'], TOK.sub(sub, t['new'])))
    return edits, sorted(set(missing), key=missing.index)


def apply(xml, edits):
    per = {}
    for spans, new in edits:
        for j, (i, a, b) in enumerate(spans):
            per.setdefault(i, []).append((a, b, new if j == 0 else ''))
    n = -1

    def rep(m):
        nonlocal n
        n += 1
        if n not in per:
            return m[0]
        s = m[3] or ''
        for a, b, new in sorted(per[n], key=lambda x: (-x[0], -x[1])):
            s = s[:a] + new + s[b:]
        op = m[2] if m[2] else m[1] + '>'
        return op + s + '</hp:t>'
    return TRE.sub(rep, xml)


def text_of(path):
    z = zipfile.ZipFile(path)
    out = []
    for nm in sorted(x for x in z.namelist() if re.match(r'Contents/section\d+\.xml', x)):
        for p in re.split(r'</hp:p>', z.read(nm).decode('utf-8')):
            t = ''.join(re.sub(r'<[^>]+>', ' ', m[3] or '') for m in TRE.finditer(p))
            if t.strip():
                out.append(html.unescape(t))
    return '\n'.join(out)


def fill(fid, data, outdir, force=False):
    forms = load('forms.json')
    if fid not in forms:
        raise Stop(f'없는 양식: {fid} (list로 확인)')
    form, d, warn = forms[fid], json.loads(json.dumps(data, ensure_ascii=False)), []
    calc(form, d, warn)
    err = check_dates(fid, d, warn)
    if err and not force:
        raise Stop(' / '.join(err))
    warn += [f'(강제 작성) {e}' for e in err]
    if fid == 'bill' and d.get('목적물') not in (None, '용역'):
        warn.append('본문의 "용역이 완료됨에 따라"는 원본 고정 문구입니다. ' + str(d['목적물']) + ' 계약에 맞는지 재무회계팀에 확인하세요.')
    known = KNOWN | {k for g in forms.values() for t in g['targets'] for k, _ in TOK.findall(t['new'])}
    odd = [k for k in data if k not in known and not any(x.startswith(k + '.') or re.match(re.escape(k) + r'\d', x) for x in known)]
    if odd:
        warn.append('어느 양식에도 쓰이지 않는 항목 이름: ' + ', '.join(odd))
    no_reason = fid == 'confirm' and bool(data) and not d.get('수의사유')
    if no_reason:      # 양식 원문의 '재단 계약규정 제30조'는 삭제된 규정이라 남기지 않는다
        d['수의사유'] = '지방계약법 시행령 제25조 제1항 제○호 ○목에 의거'
        warn.append('수의계약 사유의 호·목을 적어야 합니다. 양식 원문의 "재단 계약규정 제30조"는 삭제된 규정이라 시행령 조문 자리로 바꿨습니다.')
    if fid in ('confirm', 'lease_confirm') and re.search('계약규정|계약규칙', str(d.get('수의사유') or '')):
        warn.append('재단 계약규정은 삭제, 계약규칙은 2026-10-23 폐지되었습니다. 그 뒤의 계약이면 수의계약 사유를 지방계약법 시행령 제25조의 호·목으로 바꾸세요.')
    edits, missing = render(fid, form, d)
    if no_reason:
        missing.append('수의사유')
    src = zipfile.ZipFile(os.path.join(FORMS_DIR, fid + '.hwpx'))
    name = re.sub(r'[\\/:*?"<>|\r\n]', ' ', form['title'])
    cn = re.sub(r'[\\/:*?"<>|\r\n]', ' ', str(d.get('계약명') or '')).strip()[:40]
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, name + (f'_{cn}' if cn else ''))
    path, k = base + '.hwpx', 2
    while os.path.exists(path):
        path, k = f'{base}({k}).hwpx', k + 1
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as o:
        for n in src.namelist():
            b = src.read(n)
            if n == 'Contents/section0.xml':
                x = apply(b.decode('utf-8'), edits)
                # 배포자료의 붙임 번호 표시는 제출 문서에 남기지 않는다
                x = re.sub(r'(<hp:t(?:\s[^>]*)?>)\[붙임 \d+\]\s*</hp:t>', r'\1</hp:t>', x, count=1)
                b = x.encode('utf-8')
            o.writestr(n, b, zipfile.ZIP_STORED if n == 'mimetype' else zipfile.ZIP_DEFLATED)
    return {'양식': form['title'], '파일': path, '비어있는_항목': missing, '알림': warn,
            '직접_기재할_것': form.get('never', []), '주의': form.get('note', '')}


def draft(data, outdir):
    """공식 양식이 없는 문서(과업지시서 등)의 HWPX 초안: {"제목": "...", "본문": ["줄", ...]}"""
    title, body = str(data.get('제목') or '').strip(), data.get('본문') or []
    if not title or not body:
        raise Stop('초안에는 "제목"과 "본문"(줄 목록)이 필요합니다.')
    body = body.split('\n') if isinstance(body, str) else body
    src = zipfile.ZipFile(os.path.join(FORMS_DIR, 'audit_request.hwpx'))   # 글꼴·쪽 설정만 빌린다
    x = src.read('Contents/section0.xml').decode('utf-8')
    start = x.index('<hp:p ')
    paras = re.findall(r'<hp:p .*?</hp:p>', x[start:x.index('<hp:tbl')], re.S)
    pick = lambda word: next(p for p in paras[1:] if word in p)

    def line(p, text):
        done = []
        return TRE.sub(lambda m: (m[2] or m[1] + '>') + ('' if done else (done.append(1), html.escape(str(text), quote=False))[1]) + '</hp:t>', p)
    plain = pick('발신 :')
    out = [line(paras[0], ''), line(pick('일상감사 요청서</hp:t>'), title), line(plain, '※ 재단 공식 양식 아님(초안)'), line(plain, '')]
    out += [line(plain, t) for t in body]
    sec = x[:start] + ''.join(out) + '</hs:sec>'
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, re.sub(r'[\\/:*?"<>|\r\n]', ' ', title)[:60])
    path, k = base + '.hwpx', 2
    while os.path.exists(path):
        path, k = f'{base}({k}).hwpx', k + 1
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as o:
        for n in src.namelist():
            b = src.read(n)
            if n == 'Contents/section0.xml':
                b = sec.encode('utf-8')
            elif n == 'Preview/PrvText.txt':
                b = '\r\n'.join([title] + [str(t) for t in body]).encode('utf-8')
            o.writestr(n, b, zipfile.ZIP_STORED if n == 'mimetype' else zipfile.ZIP_DEFLATED)
    return {'파일': path, '알림': ['재단 공식 양식이 아닌 초안입니다.']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['list', 'fields', 'fill', 'draft', 'text'])
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--data')
    ap.add_argument('--out', default='.')
    ap.add_argument('--force', action='store_true', help='날짜·금액 오류를 무시하고 작성')
    a = ap.parse_args()
    forms = load('forms.json')
    if a.cmd == 'list':
        for k, f in forms.items():
            print(f"{k:18} {f['title']} | {f['source']} | 작성 {f['by']} | {f['when']}")
        return
    if a.cmd == 'draft':
        try:
            with open(a.data, encoding='utf-8-sig') as fp:
                print(json.dumps(draft(json.load(fp), a.out), ensure_ascii=False, indent=1))
        except Stop as e:
            sys.exit(str(e))
        return
    if a.cmd == 'text':
        for p in a.ids:
            print(text_of(p))
        return
    if a.cmd == 'fields':
        for i in a.ids:
            f = forms[i]
            ks = []
            for t in f['targets']:
                for k, ft in TOK.findall(t['new']):
                    if not k.startswith('@') and (k, ft) not in ks:
                        ks.append((k, ft))
                for k in (t.get('if') or {}):
                    if (k, '') not in ks:
                        ks.append((k, ''))
            print(f"[{i}] {f['title']}\n  " + ', '.join(re.sub(r'(행|인건비|재료비)\d+\.', r'\1[].', k) for k, _ in ks if not re.match(r'(행|인건비)([2-9]|\d\d)\.', k)))
            if f.get('rows'):
                print(f"  표 줄 수: {f['rows']}")
            print('  채우지 않음:', ', '.join(f.get('never', [])), '|', f.get('note', ''))
        return
    data = {}
    if a.data:
        with open(a.data, encoding='utf-8-sig') as fh:
            data = json.load(fh)
    code = 0
    for i in a.ids:
        try:
            print(json.dumps(fill(i, data, a.out, a.force), ensure_ascii=False, indent=1))
        except (Stop, ValueError) as e:
            code = 2
            print(json.dumps({'양식': i, '중단': str(e)}, ensure_ascii=False))
    sys.exit(code)


if __name__ == '__main__':
    main()
