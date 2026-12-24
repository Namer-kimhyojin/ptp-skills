#!/usr/bin/env python3
"""extract.js 결과(rows.txt)로 시내출장비 상세내역 엑셀을 만든다."""
import argparse, json, math, re, sys
from collections import defaultdict
from copy import copy
from datetime import datetime
from pathlib import Path
import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from budget import ORG, Budgets

ROOT = Path(__file__).resolve().parent.parent
OUTSIDE = re.compile('경주|안동|대구|서울|경산|영덕|영천|울산|구미|부산|울진|대전|세종|김천|상주|문경')
ROLE = re.compile(r'\(?\s*(운전자?|운행|동승자?)\s*\)?')
flags = []


def checksum(lines):
    h = 7
    for c in '\n'.join(lines):
        h = (h * 31 + ord(c)) % 1000000007
    return h


def names_of(name, note):
    """성명·비고에서 (이름 목록, 운전자 목록)을 뽑는다."""
    people, drivers = [], []
    for part in re.split(r'[,/、·]', name):
        n = re.sub(r'\(.*?\)', '', part).strip()
        if not n:
            continue
        people.append(n)
        if re.search('운전|운행', part):
            drivers.append(n)
    if not drivers:
        for n in people:
            if re.search(r'(운전자?|운행)\s*\)?\s*:?\s*' + re.escape(n), note) or re.search(re.escape(n) + r'\s*\(\s*(운전|운행)', note):
                drivers.append(n)
    return people, drivers


def choices(text):
    """'문서번호=이름,이름; 문서번호=없음' → {문서번호: [이름]}"""
    out = {}
    for part in filter(None, (x.strip() for x in (text or '').split(';'))):
        if '=' not in part:
            sys.exit(f'형식 오류: {part} (문서번호=이름)')
        k, v = part.split('=', 1)
        out[k.strip()] = [] if v.strip() == '없음' else [x.strip() for x in v.split(',') if x.strip()]
    return out


def pairs(text):
    out = {}
    for part in filter(None, (x.strip() for x in (text or '').split(';'))):
        if '=' not in part:
            sys.exit(f'형식 오류: {part} (사업명=통일할 사업명)')
        k, v = part.split('=', 1)
        out[k.strip()] = v.strip()
    return out


def parse(line, who, riders, budgets):
    f = line.split('|')
    if len(f) != 9:
        sys.exit(f'항목 수가 9개가 아닌 줄: {line}')
    no, title, dept, name, when, note, place, budget, by = [x.strip() for x in f]
    m = re.search(r'(\d{4})\.(\d\d)\.(\d\d) (\d\d:\d\d) ~ (\d{4})\.(\d\d)\.(\d\d) (\d\d:\d\d)(?: \(([\d.]+)\))?', when)
    if not m:
        sys.exit(f'{no}: 일시를 읽을 수 없음: {when}')
    g = m.groups()
    d1, d2 = '-'.join(g[:3]), '-'.join(g[4:7])
    s, e = (datetime.strptime(f'{a} {b}', '%Y-%m-%d %H:%M') for a, b in ((d1, g[3]), (d2, g[7])))
    hours = (e - s).total_seconds() / 3600  # 점심시간 포함
    if hours <= 0:
        sys.exit(f'{no}: 종료가 시작보다 빠름: {when}')
    if g[8] and abs(float(g[8]) - hours) > 0.01:
        flags.append(f'{no}: 본문 시간({g[8]})과 시각 차이({hours:g}시간)가 다름. 시각 기준으로 계산')
    if d1 != d2:
        flags.append(f'{no}: 외근이 이틀 이상({when}). 하루로 계산했으니 확인 필요')

    t = re.match(r"\s*\[외근\]\s*(.*?)\s*\((.*?)/(.*?)\)\s*,\s*(.*)$", title)
    t_names = [x.strip() for x in re.split('[,/]', t[1]) if x.strip()] if t else []
    t_place, t_note = (t[3].strip(), t[4].strip()) if t else ('', '')
    people, drivers = names_of(name, note)
    body_people = people
    mismatch = bool(t) and set(t_names) != set(people)
    if no in who:
        people = who[no]; drivers = [d for d in drivers if d in people]
        if not people:
            sys.exit(f'{no}: 출장자가 비어 있음')
    if mismatch:
        flags.append(f"{no}({d1[5:]}): 제목 인원 {','.join(t_names)} / 본문 인원 {','.join(body_people)} → {','.join(people)} 기준으로 작성")
    if t:
        td = re.findall(r'\d+', t[2])
        if len(td) == 3 and (int(td[1]), int(td[2])) != (s.month, s.day):
            flags.append(f'{no}: 제목 날짜 {t[2]} → 본문 {d1} 기준으로 변경')
    marked = bool(drivers)
    if len(people) > 1:
        drivers = drivers or [by if by in people else people[0]]
        if no in riders:
            bad = set(riders[no]) - set(people)
            if bad:
                sys.exit(f"{no}: 동승자 {','.join(bad)}은(는) 출장자 {','.join(people)}에 없음")
            drivers = [p for p in people if p not in riders[no]]
            if not drivers:
                sys.exit(f'{no}: 전원이 동승자일 수 없음')
    payees = drivers if len(people) > 1 else people

    content = '' if ROLE.search(note) else note
    content = content or t_note
    where = t_place if (not place or place.startswith('(')) and t_place not in ('', '외근장소') else place
    if OUTSIDE.search(where):
        flags.append(f'{no}({d1[5:]}): 장소가 시외로 보임({where}). 관내로 처리')

    if budgets.other.get(no):
        flags.append(f'{no}({d1[5:]}): 예산계정 {budgets.other[no]} → {budgets.item}로 변경')
    return dict(no=no, title=title, t_names=t_names, body_people=body_people, mismatch=mismatch, marked=marked, dept=dept, people=people, payees=payees, by=by, day=d1, s=s, e=e, hours=hours,
                when=f'{d1}({g[3]}) ~ {d2}({g[7]})', budget=budgets.label(no) if no in budgets.final else '',
                text=f"[외근]{','.join(people)}({d1.replace('-', '.')}/{where}),{content}")


def month_label(a, b):
    if a.year != b.year:
        return f'{a.year}.{a.month}월-{b.year}.{b.month}월', f'[{a.year}. {a.month}월 - {b.year}. {b.month}월]'
    p = f'{a.month}월' if a.month == b.month else f'{a.month}-{b.month}월'
    return p, f'[{a.year}. {p}]'


def main():
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('rows'); ap.add_argument('out', nargs='?')
    ap.add_argument('--start', required=True); ap.add_argument('--end', required=True)
    ap.add_argument('--count', type=int); ap.add_argument('--checksum', type=int)
    ap.add_argument('--manual', action='store_true', help='그룹웨어 추출 없이 사용자가 준 내용으로 rows.txt를 만든 경우')
    ap.add_argument('--check', action='store_true', help='엑셀을 만들지 않고 사용자 확인 대상만 출력')
    ap.add_argument('--dept', help='포함할 소속(본문 기준). 여러 개면 쉼표로. 다른 팀 외근이 섞여 있을 때 사용')
    ap.add_argument('--people', help='제목·본문 인원이 다른 건의 출장자 지정: "문서번호=이름,이름; ..."')
    ap.add_argument('--passengers', help='동승 건의 동승자: "문서번호=이름; 문서번호=없음" 또는 default(기본 판정대로)')
    ap.add_argument('--budget', help='예산 사업명 통일: "사업명=통일할 사업명; 사업명=별개; 사업명=연도통합|연도별; 문서번호=사업명 또는 재단운영비"')
    ap.add_argument('--pay-from', help='같은 날 외근의 예산이 서로 다를 때 지급할 예산의 문서번호(쉼표로 구분)')
    ap.add_argument('--summary', help='기안문용 요약 JSON 저장 경로')
    ap.add_argument('--rules', default=str(ROOT / 'assets/rules.json'))
    ap.add_argument('--template', default=str(ROOT / 'assets/template.xlsx'))
    a = ap.parse_args()
    if not a.check and not a.out:
        ap.error('저장할 엑셀 경로가 필요함')
    rules = json.loads(Path(a.rules).read_text(encoding='utf-8'))
    lines = [l.rstrip('\r') for l in Path(a.rows).read_text(encoding='utf-8').split('\n') if l.strip()]
    if not a.manual and (a.count is None or a.checksum is None):
        ap.error('--count와 --checksum이 필요함 (직접 만든 rows.txt는 --manual)')
    if not a.manual and (len(lines) != a.count or checksum(lines) != a.checksum):
        sys.exit(f'옮겨 적기 오류: 건수 {len(lines)}/{a.count}, 체크섬 {checksum(lines)}/{a.checksum}. rows.txt를 원본과 대조할 것')
    if not lines:
        sys.exit('해당 기간에 외근 기안이 없음')
    depts = defaultdict(int)
    for l in lines:
        depts[(l.split('|') + [''] * 3)[2].strip()] += 1
    if a.dept:
        want = {x.strip() for x in a.dept.split(',') if x.strip()}
        if want - set(depts):
            sys.exit(f"없는 소속: {', '.join(want - set(depts))}. 있는 소속: {', '.join(depts)}")
        lines = [l for l in lines if l.split('|')[2].strip() in want]
    elif len(depts) > 1 and not a.check:
        sys.exit('소속이 여러 개임: ' + ', '.join(f'{k} {v}건' for k, v in depts.items()) + '. 사용자에게 확인해 --dept로 넘길 것')
    who = choices(a.people)
    riders = {} if a.passengers == 'default' else choices(a.passengers)
    budgets = Budgets({l.split('|')[0].strip(): l.split('|')[7].strip() for l in lines if l.count('|') == 8}, pairs(a.budget), rules['budget_item'], rules['budget_label'])
    pay_from = {x.strip() for x in (a.pay_from or '').split(',') if x.strip()}
    trips = [parse(l, who, riders, budgets) for l in lines]
    unknown = (set(who) | set(riders) | pay_from) - {t['no'] for t in trips}
    if unknown:
        sys.exit(f"없는 문서번호: {', '.join(unknown)}")
    outside = [t['no'] for t in trips if not a.start <= t['day'] <= a.end]
    if outside:
        sys.exit(f'기간 밖 문서가 섞임: {outside}')

    shared = [t for t in trips if len(t['people']) > 1]
    if a.check:
        if len(depts) > 1 and not a.dept:
            print('[0] 소속이 여러 개임: ' + ', '.join(f'{k} {v}건' for k, v in depts.items()))
        print(f"[1] 제목과 본문의 인원이 다른 기안: {sum(t['mismatch'] for t in trips)}건")
        for t in trips:
            if t['mismatch']:
                print(f"- {t['no']} | {t['when']} | 제목: {','.join(t['t_names'])} | 본문: {','.join(t['body_people'])} | {t['title']}")
        print(f'[2] 동승 기안: {len(shared)}건')
        for t in shared:
            print(f"- {t['no']} | {t['when']} | 출장자: {','.join(t['people'])} | 기본 동승자: {','.join(p for p in t['people'] if p not in t['payees'])} | 근거: {'본문 표시' if t['marked'] else '표시 없음, 신청인을 운전자로 추정'}")
        print(budgets.report())
        same = defaultdict(list)
        for t in trips:
            for p in t['people']:
                same[p, t['day']].append(t)
        clash = {k: v for k, v in same.items() if len({t['budget'] for t in v}) > 1 and any(k[0] in t['payees'] for t in v)}
        print(f'[4] 같은 날 예산이 다른 외근: {len(clash)}건')
        for (p, day), v in clash.items():
            print(f"- {p} {day} | " + ' / '.join(f"{t['no']}: {t['budget'] or '미정'}" for t in v))
        return
    if budgets.pending():
        sys.exit('예산 사업명 확인이 끝나지 않음. 사용자에게 확인해 --budget으로 넘길 것\n' + budgets.report())
    if a.passengers != 'default':
        left = [t['no'] for t in shared if t['no'] not in riders]
        if left:
            sys.exit(f"동승자 확인이 안 된 기안: {', '.join(left)}. --check 결과를 사용자에게 보이고 --passengers로 넘길 것")
    for t in shared:
        rest = [p for p in t['people'] if p not in t['payees']]
        flags.append(f"{t['no']}({t['day'][5:]}): 동승자 {','.join(rest) or '없음(모두 지급)'}")

    # 지급 대상 행: 운전자(또는 단독 출장자). 동승자는 같은 날 본인 외근이 있을 때만 합산용으로 포함
    paid = defaultdict(list)
    for t in trips:
        for p in t['payees']:
            paid[p].append(t)
    if rules['count_passenger_same_day']:
        for t in trips:
            for p in set(t['people']) - set(t['payees']):
                if any(x['day'] == t['day'] for x in paid.get(p, []) if p in x['payees']):
                    paid[p].append(t)
                    flags.append(f"{t['no']}({t['day'][5:]}): {p}은(는) 동승이지만 같은 날 별도 외근과 시간 합산")

    def amount(h):
        return min(rules['over_amount'] if h >= rules['threshold_hours'] else rules['under_amount'], rules['daily_max'])

    blocks = defaultdict(lambda: defaultdict(list))  # 소속 → 출장자 → 하루 묶음
    for p in sorted(paid, key=lambda n: (-len(paid[n]), n)):
        days = defaultdict(list)
        for t in sorted(paid[p], key=lambda t: t['s']):
            days[t['day']].append(t)
        for day, ts in days.items():
            for x, y in zip(ts, ts[1:]):
                if y['s'] < x['e']:
                    flags.append(f"{x['no']}·{y['no']}({day[5:]}): {p}의 외근 시간이 겹침. 단순 합산했으니 확인 필요")
            if len({t['budget'] for t in ts}) > 1:
                pick = [t for t in ts if t['no'] in pay_from]
                if len({t['budget'] for t in pick}) != 1:
                    sys.exit(f"{p} {day}: 같은 날 외근의 예산이 다름(" + ', '.join(f"{t['no']} {t['budget']}" for t in ts) + '). 사용자에게 확인해 --pay-from으로 넘길 것')
                flags.append(f"{day[5:]}: {p}의 같은 날 외근 예산이 달라 {pick[0]['no']}의 예산({pick[0]['budget']})으로 지급")
            else:
                pick = ts
            h = sum(t['hours'] for t in ts)
            blocks[ts[0]['dept']][p].append((pick[0]['budget'], ts, amount(h), h >= rules['threshold_hours']))

    wb = openpyxl.load_workbook(a.template); ws = wb.active
    # 양식 4~13행은 행 종류별 서식 견본
    kinds = ['first', 'mid', 'newbudget', 'sub', 'total', 'blank', 'head', 's_first', 's_mid', 's_total']
    style = {k: ([copy(ws.cell(r, c)._style) for c in range(1, 9)], ws.row_dimensions[r].height) for r, k in enumerate(kinds, 4)}
    for m in list(ws.merged_cells.ranges):
        if m.min_row > 1:
            ws.unmerge_cells(str(m))
    ws.delete_rows(4, 40)
    for r in [r for r in ws.row_dimensions if r > 3]:
        del ws.row_dimensions[r]

    def row(r, kind):
        for c in range(1, 9):
            ws.cell(r, c)._style = copy(style[kind][0][c - 1])
        ws.row_dimensions[r].height = style[kind][1]

    def merge(c1, r1, c2, r2):
        if (c1, r1) != (c2, r2):
            ws.merge_cells(f'{c1}{r1}:{c2}{r2}')

    def budget_cells(r1, r2, text):
        """예산명 칸을 합치고, 글이 칸보다 길면 행 높이를 늘린다."""
        merge('H', r1, 'H', r2)
        lines = math.ceil(sum(2 if ord(ch) > 0x2000 else 1 for ch in text) * 1.05 / ws.column_dimensions['H'].width)
        have = sum(ws.row_dimensions[i].height for i in range(r1, r2 + 1))
        if lines * 14 + 4 > have:
            ws.row_dimensions[r1].height += lines * 14 + 4 - have

    p1, p2 = month_label(datetime.fromisoformat(a.start), datetime.fromisoformat(a.end))
    ws['A1'] = f"[{'·'.join(blocks)} {p1} 시내출장비 상세내역]"; ws['A2'] = p2
    r, subs, bud, report, total = 4, [], defaultdict(list), [], 0
    people, budsum = [], defaultdict(int)
    for di, (dept, persons) in enumerate(blocks.items()):
        top = r
        for person, days in persons.items():
            days.sort(key=lambda d: (not d[0].startswith(ORG), d[0], d[1][0]['s']))
            start = h0 = r; prev = None; psum = n = 0
            for budget, ts, won, _ in days:
                f0 = r
                for t in ts:
                    row(r, 'first' if r == start else 'mid')
                    ws.cell(r, 3, t['when']); ws.cell(r, 4, f"{t['hours']:.2f}시간")
                    ws.cell(r, 5, t['text']); ws.cell(r, 7, t['no'])
                    if budget != prev:
                        if prev:
                            budget_cells(h0, r - 1, prev); bud[prev].append(f'SUM(F{h0}:F{r - 1})')
                            ws.cell(r, 8)._style = copy(style['newbudget'][0][7])
                        ws.cell(r, 8, budget); h0, prev = r, budget
                    r += 1; n += 1
                ws.cell(f0, 6, won); psum += won; budsum[budget] += won
                if len(ts) > 1:
                    al = copy(ws.cell(f0, 6).alignment); al.vertical = 'center'; ws.cell(f0, 6).alignment = al
                    merge('F', f0, 'F', r - 1)
            budget_cells(h0, r - 1, prev); bud[prev].append(f'SUM(F{h0}:F{r - 1})')
            ws.cell(start, 2, person); merge('B', start, 'B', r - 1)
            row(r, 'sub'); ws.cell(r, 2, '소    계'); ws.cell(r, 6, f'=SUM(F{start}:F{r - 1})'); merge('B', r, 'E', r)
            subs.append(f'F{r}'); r += 1
            report.append(f'{person}: {n}행 {psum:,}원'); total += psum
            over = sum(d[3] for d in days)
            people.append(dict(dept=dept, name=person, under=len(days) - over, over=over, amount=psum))
        if di == len(blocks) - 1:
            row(r, 'total'); ws.cell(r, 2, '합    계'); ws.cell(r, 6, '=' + '+'.join(subs)); merge('B', r, 'E', r); r += 1
        ws.cell(top, 1)._style = copy(style['first'][0][0]); ws.cell(top, 1, dept); merge('A', top, 'A', r - 1)
    row(r, 'blank'); r += 1

    def line(kind, label, text, val, note):
        row(r, kind)
        if label:
            ws.cell(r, 1, label)
        ws.cell(r, 2, text); ws.cell(r, 6, val); ws.cell(r, 7, note); merge('B', r, 'E', r); merge('G', r, 'H', r)

    line('head', '구 분', '내 용', '금액', '비 고'); r += 1; q = r
    for i, (b, parts) in enumerate(bud.items()):
        line('s_first' if i == 0 else 's_mid', '예산과목' if i == 0 else None, b, '=' + '+'.join(parts), '-'); r += 1
    merge('A', q, 'A', r - 1)
    line('s_total', None, '합 계', f'=SUM(F{q}:F{r - 1})', '-')
    ws.print_area = f'A1:H{r}'; ws.print_title_rows = '3:3'
    wb.save(a.out)
    if a.summary:
        Path(a.summary).write_text(json.dumps(dict(
            team='·'.join(blocks) if len(blocks) < 3 else f'{next(iter(blocks))} 외 {len(blocks) - 1}개 부서', start=a.start, end=a.end, total=total,
            rate=dict(hours=rules['threshold_hours'], under=amount(0), over=amount(rules['threshold_hours'])),
            people=people, budgets=[dict(name=k, amount=v) for k, v in budsum.items()]), ensure_ascii=False, indent=1), encoding='utf-8')

    for name in dict.fromkeys(budgets.final.values()):
        raw = {budgets.raw[no] for no, v in budgets.final.items() if v == name}
        if name != ORG and len(raw) > 1:
            flags.append(f'예산 사업명 {len(raw)}가지 표기를 "{name}" 하나로 통일')

    print(f'기안 {len(trips)}건'); print('\n'.join(report)); print(f'합계: {total:,}원'); print('확인사항:')
    print('\n'.join('- ' + f for f in dict.fromkeys(flags)) or '- 없음')


if __name__ == '__main__':
    main()
