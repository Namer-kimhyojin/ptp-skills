#!/usr/bin/env python
"""계약 건별 일정 관리 (표준 라이브러리). 사용법과 알림 절차는 references/case-management.md
  contract_case.py new 계약건.json --계약명 "홍보영상 제작" --경로 협상 --목적물 용역 --추정가격 1.5억 --공고예정일 2027-02-01 [--계약예정일 ...] [--완료예정일 ...] [--재원 국고보조금] [--심의]
  contract_case.py show 계약건.json                 일정표, D-day, 순서 오류
  contract_case.py set 계약건.json 협의 --날짜 2027-01-10 --상태 확정 [--메모 ...]
  contract_case.py add 계약건.json --단계 "제안서 평가" --날짜 2027-03-20 --상태 확정
  contract_case.py due 폴더 [--일 7]                 폴더 안 모든 계약 건에서 지난 것과 곧 올 것
  contract_case.py ics 계약건.json [--전부]           달력 파일(.ics, 확정 일정 + 알림) 만들기
경로: 자체 수의 견적 경쟁 2단계 협상 쇼핑몰 조달 / 상태: 예상 확정 완료 취소 / 견적 마감은 근무일(data/holidays.json)로 세고, 다른 날짜가 쉬는 날이면 경고한다."""
import argparse, glob, hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ptp_common import json, to_int, dt, load, is_work, add_work, holiday_name, holiday_note

ROUTES = ('자체', '수의', '견적', '경쟁', '2단계', '협상', '쇼핑몰', '조달')
STATES = ('예상', '확정', '완료', '취소')
D = dt.date.fromisoformat
W = '월화수목금토일'


def die(m):
    print(m)
    sys.exit(1)


def off(d, n):
    return (d + dt.timedelta(n)).isoformat()


def back_work(d, n):
    """d에서 거꾸로 세어 n번째 근무일"""
    while n > 0:
        d -= dt.timedelta(1)
        n -= is_work(d)
    return d.isoformat()


def notice_days(route, kind, est, fund=None):
    v = lambda k: load('criteria.json')['값'][k]['값']
    if route == '견적':
        return 3
    if route in ('협상', '2단계'):
        n = 10 if est < 10 ** 8 else 20 if est < 10 ** 9 else 40
        return max(n, 40) if route == '협상' and fund == '국고보조금' and est >= v('고시금액_물품용역') else n
    return 7 if est < 10 ** 9 else 15 if est < 5 * 10 ** 9 else 40 if kind == '공사' and est >= v('고시금액_공사') else 30


def plan(route, kind, est, notice, sign, done, fund, review):
    out = []

    def add(i, name, day, who, why, alarm=(7, 1)):
        out.append({'id': i, '단계': name, '날짜': day, '상태': '예상', '담당': who, '근거': why, '알림': list(alarm), '메모': ''})
    base = notice or sign
    comp = route in ('견적', '경쟁', '2단계', '협상')
    if review:
        add('심의', '연구장비 심의 결과(도입인정) 받기', None, '발주부서', '표준지침 제18조 · 심의 일정은 ZEUS에서 확인해 직접 입력. 품의보다 먼저', (30, 7))
    if base:
        if route != '자체':
            add('협의', '재무회계팀 협의(늦어도)', off(base, -14), '발주부서', '붙임1: 공고·계약 예정일 최소 14일 전')
        pre = 6 if est >= 5 * 10 ** 7 and kind != '공사' and comp else 1
        approve = off(base, -(pre + 1))
        if est >= 4545455 or est * 11 // 10 >= 5 * 10 ** 6:
            add('일상감사', '일상감사 요청서 발송(늦어도)', back_work(D(approve), 7), '발주부서', '내부감사규정 별표 1. 감사팀 접수 다음 날부터 근무일 7일', (3, 1))
        add('품의', '품의 결재 완료(늦어도)', approve, '발주부서·전결권자', '직제 및 책임규정 별표 3. 집행·발주 요청 전', (3, 1))
        if pre == 6:
            add('사전공개', '구매규격 사전공개 시작(늦어도)', off(base, -6), '발주부서·재무회계팀', '붙임1 5일. 공고 전날까지 5일을 채움' + (' · 2인 견적은 생략 가능 여부 확인' if route == '견적' else ''), (3, 1))
    if comp and notice:
        n = notice_days(route, kind, est, fund)
        add('공고', '나라장터 공고', notice.isoformat(), '재무회계팀', '공고일', (3, 1))
        if route == '견적':
            # 공고 다음 날부터 근무일 3일을 채운 다음 근무일(decide.py와 같은 계산)
            add('마감', '견적 제출 마감(빨라도)', add_work(notice, 4).isoformat(), '재무회계팀', '3일 이상(토·공휴일 제외, 붙임1). ' + holiday_note(), (1,))
        else:
            add('마감', '입찰·제안서 마감(빨라도)', off(notice, n + 1), '재무회계팀', f'마감 전날부터 거꾸로 {n}일(시행령 제35조' + ('⑤' if route in ('협상', '2단계') else ' · 붙임1') + ('. 국고보조금은 국가계약법 시행령 제35조⑤와 긴 쪽, 통합관리지침 제21조⑨' if route == '협상' and fund == '국고보조금' else '') + ')', (3, 1))
    if comp and not notice:
        add('공고', '나라장터 공고', None, '재무회계팀', '공고 예정일이 정해지면 입력', (3, 1))
    if route in ('협상', '2단계'):
        add('평가', '규격·제안서 평가', None, '발주부서', '마감 뒤. 위원회 일정이 정해지면 입력', (7, 1))
    add('계약', '계약 체결(전자계약)', sign.isoformat() if sign else None, '재무회계팀' if route != '자체' else '발주부서', '확정되면 입력', (3, 1))
    if fund == '국고보조금':
        add('e나라도움', 'e나라도움 계약서 등록(늦어도)', off(sign, 15) if sign else None, '발주부서', '통합관리지침 제21조⑤ 계약 체결 후 15일', (5, 1))
    add('완료', '계약기간 종료·완료', done.isoformat() if done else None, '업체', '계약서', (30, 7, 1))
    add('검사', '검사 완료(늦어도)', off(done, 14) if done else None, '발주부서', '시행령 제64조: 완료 통지를 받은 날부터 14일. 통지일이 다르면 고침', (7, 3, 1))
    add('청구', '대금청구서 접수', None, '업체', '검사조서 결재 완료일 이후', (1,))
    add('지급', '대금 지급(늦어도)', None, '재무회계팀' if route != '자체' else '발주부서', '시행령 제67조: 청구를 받은 날부터 5일(토·공휴일 제외)', (3, 1))
    if review:
        add('ZEUS', 'ZEUS 등록(늦어도)', None, '발주부서', '표준지침 제28조: 자산등재 완료 후 30일 이내', (14, 3))
    add('하자', '하자보증기간 만료', None, '발주부서', '전체 목적물 인수일과 검사 완료일 중 먼저 온 날부터(시행령 제69조' + ('①. 부분 완료로 관리·사용하면 부분 인수일과 공고에 따른 관리·사용 개시일 중 먼저 온 날. 기간 중 연 2회 이상 하자검사, 만료 때 따로 검사: 시행령 제70조①, 시행규칙 제69조①)' if kind == '공사' else '②)'), (30,))
    return out


ORDER = ['심의', '협의', '일상감사', '품의', '사전공개', '공고', '마감', '평가', '계약', '완료', '검사', '청구', '지급', '하자']


def read(p):
    try:
        with open(p, encoding='utf-8') as f:
            c = json.load(f)
    except FileNotFoundError:
        die(f'{p}가 없습니다. new로 먼저 만드세요.')
    if not isinstance(c, dict) or '일정' not in c or '계약명' not in c:
        die(f'{p}는 계약 건 파일이 아닙니다.')
    return c


def save(p, c):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(c, ensure_ascii=False, indent=1) + '\n')
    os.replace(p + '.tmp', p)


def warns(c, today):
    w, pos = [], {x['id']: D(x['날짜']) for x in c['일정'] if x['날짜'] and x['상태'] != '취소'}
    seq = [i for i in ORDER if i in pos]
    for a, b in zip(seq, seq[1:]):
        if pos[a] > pos[b]:
            w.append(f'순서 확인: {a}({pos[a]})이(가) {b}({pos[b]})보다 늦습니다.')
    if {'협의', '공고'} <= pos.keys() and (pos['공고'] - pos['협의']).days < 14:
        w.append('협의가 공고 예정일 14일 전보다 늦습니다(붙임1: 미이행 시 협조 불가).')
    n = c.get('공고일수')
    if n and {'공고', '마감'} <= pos.keys() and (pos['마감'] - pos['공고']).days < n + 1:
        w.append(f'마감이 공고 {n}일을 채우지 못합니다.')
    for x in c['일정']:
        if x['날짜'] and x['상태'] in ('예상', '확정'):
            d = D(x['날짜'])
            if d < today:
                w.append(f"{x['단계']} {x['날짜']}이(가) 지났습니다(완료했으면 상태를 바꾸고, 아니면 날짜를 다시 잡습니다).")
            elif d.weekday() > 4:
                w.append(f"{x['단계']} {x['날짜']}은(는) {W[d.weekday()]}요일입니다. 앞당길지 확인하세요.")
            elif not is_work(d):
                w.append(f"{x['단계']} {x['날짜']}은(는) 공휴일({holiday_name(d)})입니다. 앞당길지 확인하세요.")
    y = [x for x in c['일정'] if x['id'] in ('완료', '검사', '지급') and x['날짜'] and D(x['날짜']).month == 12 and x['상태'] != '완료']
    if y:
        w.append('12월 일정이 있습니다. 그해 비용은 그해 지급이 원칙입니다(재무회계규정 제26조③).')
    return w


def dday(d, today):
    n = (d - today).days
    return 'D-day' if n == 0 else f'D-{n}' if n > 0 else f'D+{-n}'


def show(c, today):
    print(f"# {c['계약명']} ({c['경로']} · {c['목적물']})")
    for x in sorted(c['일정'], key=lambda x: (x['날짜'] is None, x['날짜'] or '')):
        d = x['날짜'] and D(x['날짜'])
        print(f"{x['날짜'] + '(' + W[d.weekday()] + ')' if d else '날짜 미정     '} | {dday(d, today) if d and x['상태'] in ('예상', '확정') else '-':6} | {x['상태']} | {x['id']} | {x['단계']} | {x['담당']} | {x['근거']}" + (f" | {x['메모']}" if x['메모'] else ''))
    for m in warns(c, today):
        print('! ' + m)


def esc(s):
    return s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def fold(s):
    out, cur = [], b''
    for ch in s:
        b = ch.encode()
        if len(cur) + len(b) > 73:
            out.append(cur)
            cur = b' '
        cur += b
    return b'\r\n'.join(out + [cur])


def ics(c, everything=False):
    L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//ptp-contract-guide//KO', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH']
    stamp, n = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ'), 0
    for x in c['일정']:
        ok = x['상태'] == '확정' or everything and x['상태'] == '예상'
        if not x['날짜'] or not (ok or x['상태'] == '취소' and x.get('내보냄')):
            continue
        x['내보냄'] = x.get('내보냄', 0) + 1
        d = D(x['날짜'])
        uid = hashlib.sha256((c['번호'] + x['id']).encode()).hexdigest()[:24] + '@ptp-contract-guide'
        L += ['BEGIN:VEVENT', f'UID:{uid}', f'DTSTAMP:{stamp}', f"SEQUENCE:{x['내보냄']}", f'DTSTART;VALUE=DATE:{d:%Y%m%d}', f'DTEND;VALUE=DATE:{d + dt.timedelta(1):%Y%m%d}',
              'SUMMARY:' + esc(('(예상) ' if x['상태'] == '예상' else '') + f"[계약] {c['계약명']} - {x['단계']}"),
              'DESCRIPTION:' + esc(f"담당: {x['담당']}\n근거: {x['근거']}" + (f"\n메모: {x['메모']}" if x['메모'] else '')),
              'STATUS:' + ('CANCELLED' if x['상태'] == '취소' else 'CONFIRMED' if x['상태'] == '확정' else 'TENTATIVE'), 'TRANSP:TRANSPARENT']
        if x['상태'] != '취소':
            for k in x['알림']:     # 종일 일정: k일 전 오전 9시
                L += ['BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + esc(f"{x['단계']} {k}일 전"), f'TRIGGER:-P{k - 1}DT15H' if k > 1 else 'TRIGGER:-PT15H', 'END:VALARM']
        L.append('END:VEVENT')
        n += 1
    return b'\r\n'.join(fold(s) for s in L + ['END:VCALENDAR']) + b'\r\n', n


def main():
    ap = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__)
    ap.add_argument('cmd', choices=['new', 'show', 'set', 'add', 'due', 'ics'])
    ap.add_argument('pos', nargs='+')
    for k in '계약명 경로 목적물 추정가격 공고예정일 계약예정일 완료예정일 재원 날짜 상태 메모 단계 담당 알림 오늘'.split():
        ap.add_argument('--' + k, default='')
    ap.add_argument('--일', type=int, default=7)
    for k in ('심의', '전부'):
        ap.add_argument('--' + k, action='store_true')
    a = ap.parse_intermixed_args()
    p = a.pos[0]
    for k in ('공고예정일', '계약예정일', '완료예정일', '날짜', '오늘'):
        if getattr(a, k) and getattr(a, k) != '미정':
            try:
                D(getattr(a, k))
            except ValueError:
                die(f'--{k}는 2027-02-01처럼 적습니다.')
    today = D(a.오늘) if a.오늘 else dt.date.today()
    day = lambda k: D(getattr(a, k)) if getattr(a, k) else None
    if a.상태 and a.상태 not in STATES:
        die('상태: ' + ' '.join(STATES))
    if a.cmd == 'new':
        if os.path.exists(p):
            die(f'{p}가 이미 있습니다. set으로 고치거나 다른 이름을 쓰세요.')
        if not a.계약명 or a.경로 not in ROUTES or a.목적물 not in ('물품', '용역', '공사') or not a.추정가격:
            die('--계약명, --경로 ' + '|'.join(ROUTES) + ', --목적물 물품|용역|공사, --추정가격이 필요합니다.')
        est = to_int(a.추정가격)
        c = {'번호': dt.datetime.now().strftime('%Y%m%d%H%M%S%f'), '계약명': a.계약명, '경로': a.경로, '목적물': a.목적물, '추정가격': est, '재원': a.재원,
             '공고일수': notice_days(a.경로, a.목적물, est, a.재원) if a.경로 in ('경쟁', '협상', '2단계') else None,
             '일정': plan(a.경로, a.목적물, est, day('공고예정일'), day('계약예정일'), day('완료예정일'), a.재원, a.심의)}
        save(p, c)
        show(c, today)
    elif a.cmd == 'show':
        show(read(p), today)
    elif a.cmd in ('set', 'add'):
        c = read(p)
        if a.cmd == 'add':
            if not a.단계:
                die('--단계가 필요합니다.')
            ks = {x['id'] for x in c['일정']}
            i = a.단계 if a.단계 not in ks else next(f'{a.단계}{n}' for n in range(2, 99) if f'{a.단계}{n}' not in ks)
            x = {'id': i, '단계': a.단계, '날짜': None, '상태': '예상', '담당': '', '근거': '', '알림': [7, 1], '메모': ''}
            c['일정'].append(x)
        else:
            x = next((x for x in c['일정'] if len(a.pos) > 1 and x['id'] == a.pos[1]), None) or die('일정 id: ' + ', '.join(x['id'] for x in c['일정']))
        if a.날짜:
            x['날짜'] = None if a.날짜 == '미정' else a.날짜
        if a.상태 in ('확정', '완료') and not x['날짜']:
            die('날짜가 없으면 확정·완료로 둘 수 없습니다.')
        x['상태'] = a.상태 or x['상태']
        x['메모'], x['담당'] = a.메모 or x['메모'], a.담당 or x['담당']
        if a.알림:
            x['알림'] = sorted({int(n) for n in a.알림.split(',')}, reverse=True)
        save(p, c)
        show(c, today)
        if x.get('내보냄') and (a.날짜 or a.상태):
            print('! 이미 달력으로 내보낸 일정입니다. ics를 다시 만들어 넣거나 연결된 달력·예약 알림도 함께 고칩니다.')
    elif a.cmd == 'due':
        rows = []
        for f in sorted(glob.glob(os.path.join(p, '**', '*.json'), recursive=True)):
            try:
                with open(f, encoding='utf-8') as fh:
                    c = json.load(fh)
                items = c['일정'] if c.get('번호') else []
            except Exception:
                continue
            for x in items:
                if x['날짜'] and x['상태'] in ('확정', '예상'):
                    n = (D(x['날짜']) - today).days
                    if n < 0 or n <= a.일 or n in x['알림']:
                        rows.append((x['날짜'], n, c['계약명'], x))
        rows.sort(key=lambda r: r[0])
        for d, n, name, x in rows:
            print(f"{'지남' if n < 0 else dday(D(d), today)} | {d}({W[D(d).weekday()]}) | {name} | {x['단계']} | {x['상태']} | {x['담당']}")
        if not rows:
            print('알릴 일정 없음')
    else:
        c = read(p)
        b, n = ics(c, a.전부)
        if not n:
            die('확정된 일정이 없습니다. set으로 확정하거나 --전부(예상 포함)를 씁니다.')
        out = os.path.splitext(p)[0] + '.ics'
        with open(out, 'wb') as f:
            f.write(b)
        save(p, c)
        print(f'{out} ({n}건)')


if __name__ == '__main__':
    main()
