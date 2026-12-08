#!/usr/bin/env python
"""자기개선 대장과 관문 (표준 라이브러리). 절차는 references/self-improve.md
  improve.py brief                         답하기 전: 이 판에 아직 없는 확인된 사실, 열린 항목
  improve.py add --종류 빠짐 --내용 "..." --재현 "질문 또는 decide 인자" --찾은이 자기점검
  improve.py set G-001 확인 --출처 원문 --근거 "지침 제18조①" --사실 "3억원 이상 연구장비는 …"
  improve.py set G-001 승인 --승인 "사용자 2026-12-03: 네, 반영해 줘"
  improve.py set G-001 반영 --회귀 D-01,Q-01    (고치고 시험을 넣은 뒤)
  improve.py set G-001 보류|기각|사람 --사유 "..."   (사람 = 담당자 답을 기다림)
  improve.py list [상태]   /  stats  /  questions  /  round --질문 Q-01 --새발견 0
  improve.py watch                         내장 법령의 시행일이 바뀌었으면 대장에 올린다
  improve.py check [--양식변경] [--빠르게]  관문: 시험·원칙·근거·개인정보·이전 판보다 줄어든 것(--빠르게는 고치는 중간에: 시험 파일을 건너뜀)
  improve.py release --요약 "..."          관문 통과 → 판 올림 → 보관 → .skill 만들고 풀어서 대조
  improve.py rollback 1.0.0 --확인          보관한 판으로 되돌림
  improve.py merge 파일.json                다른 곳의 대장을 합침(상태는 '발견'으로)
  improve.py init                          이 폴더를 원본으로 기록(다른 폴더에서도 대장을 찾게)"""
import argparse, collections, datetime, filecmp, hashlib, os, re, shutil, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ptp_common import BASE, load, json

WS = 'ptp-contract-guide-workspace'
KINDS = ('빠짐', '틀림', '개정', '불명확', '양식', '도구', '절차', '확인답변')
FINDERS = ('자기점검', '사용자', '시험', '법령감시')
NEXT = {'발견': ('확인', '보류', '기각', '사람'), '사람': ('확인', '보류', '기각'), '보류': ('발견', '확인', '기각', '사람'),
        '확인': ('승인', '보류', '기각', '사람'), '승인': ('반영', '보류', '기각'), '반영': (), '기각': ('발견',)}
PII = re.compile(r'01[016789]-?\d{3,4}-?\d{4}|\d{6}-[1-4]\d{6}|\b\d{3}-\d{2}-\d{5}\b|[\w.+-]+@[\w-]+\.[A-Za-z]{2,}|\b\d{3,6}-\d{2,6}-\d{5,}\b')
today = lambda: datetime.date.today().isoformat()


def home():
    e = os.environ.get('PTP_GUIDE_HOME')
    if e:
        return e
    for start in (os.getcwd(), os.path.dirname(BASE)):
        p = os.path.abspath(start)
        while True:
            if os.path.isdir(os.path.join(p, WS)):
                return os.path.join(p, WS, 'improve')
            q = os.path.dirname(p)
            if q == p:
                break
            p = q
    u = os.path.join(os.path.expanduser('~'), '.ptp-contract-guide')
    try:
        with open(os.path.join(u, 'home.txt'), encoding='utf-8') as f:
            p = f.read().strip()
        if os.path.isdir(p):
            return p
    except OSError:
        pass
    return u


H = home()
LEDGER, REL = os.path.join(H, '개선대장.json'), os.path.join(H, '판')


def ledger():
    try:
        with open(LEDGER, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {'항목': [], '회차': [], '판': [], '감시일': None}


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    os.replace(p + '.tmp', p)


def save(d):
    write(LEDGER, json.dumps(d, ensure_ascii=False, indent=1) + '\n')


def die(m):
    print(m)
    sys.exit(1)


def ver(s):
    return tuple(int(x) for x in s.split('.'))


def new_id(d):
    return 'G-%03d' % (max([int(x['id'][2:]) for x in d['항목']] or [0]) + 1)


def find(d, i):
    for x in d['항목']:
        if x['id'] == i:
            return x
    die(f'{i}이(가) 대장에 없습니다.')


def clean_text(*s):
    for x in s:
        if x and PII.search(x):
            die('전화번호·전자우편·주민번호·사업자번호·계좌로 보이는 값이 있어 적지 않았습니다. 업체·개인 정보를 빼고 일반화해 주세요.')


def add(d, 종류, 내용, 재현='', 찾은이='자기점검', 점검='', 근거=''):
    clean_text(내용, 재현, 근거)
    same = [x for x in d['항목'] if x['내용'] == 내용 and x['상태'] != '기각']
    if same:
        same[0]['재발'] = same[0].get('재발', 0) + 1
        return same[0], False
    x = {'id': new_id(d), '날짜': today(), '종류': 종류, '내용': 내용, '재현': 재현, '찾은이': 찾은이, '점검': 점검, '근거': 근거, '출처': '', '승인': '',
         '회귀': [], '상태': '발견', '판': '', '이력': [f'{today()} 발견']}
    d['항목'].append(x)
    return x, True


# --- 관문 ---
def files(root):
    out = {}
    for r, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in ('__pycache__', '.git')]
        for f in fs:
            if not f.endswith(('.pyc', '.tmp')):
                p = os.path.join(r, f)
                out[os.path.relpath(p, root).replace(os.sep, '/')] = p
    return out


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def jload(root, name):
    try:
        with open(os.path.join(root, 'data', name), encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def ids(c):
    return {x['id'] for k in ('판정', '질문') for x in c.get(k, [])}


def run_cases(cases):
    import decide
    bad = []
    for c in cases.get('판정', []):
        try:
            t = json.dumps(decide.decide(**c['입력']), ensure_ascii=False)
        except (Exception, SystemExit) as e:
            bad.append(f"{c['id']}: 실행 실패 {type(e).__name__} {e}")
            continue
        bad += [f"{c['id']}: 있어야 할 '{w}' 없음" for w in c.get('있어야', []) if w not in t]
        bad += [f"{c['id']}: 없어야 할 '{w}' 있음" for w in c.get('없어야', []) if w in t]
    return bad


def last_release(d):
    for r in reversed(d['판']):
        p = os.path.join(REL, r['판'])
        if os.path.isdir(p):
            return r['판'], p
    return None, None


def check(d, form_ok=False, quick=False):
    bad, note = [], []
    fs = files(BASE)
    sk = open(os.path.join(BASE, 'SKILL.md'), encoding='utf-8').read()
    m = re.match(r'---\nname: ptp-contract-guide\ndescription: (.+)\n---\n', sk)
    if not m:
        bad.append('SKILL.md 머리말 형식')
    elif len(m[1]) > 1024:
        bad.append(f'설명이 1024자를 넘음({len(m[1])})')
    if sk.count('\n') > 300:
        bad.append('SKILL.md가 300줄을 넘음: 참고자료로 옮길 것')
    cases, prin, crit = jload(BASE, 'cases.json'), jload(BASE, 'principles.json'), load('criteria.json')
    for k, x in crit['값'].items():
        if not all(x.get(n) not in (None, '') for n in ('값', '기준', '근거')):
            bad.append(f'criteria 값 {k}: 값·기준·근거가 모두 있어야 함')
    for k, x in crit['법령'].items():
        if not all(n in x for n in ('kind', 'name', '시행')):
            bad.append(f'criteria 법령 {k}')
    for p in prin.get('원칙', []):
        t = open(fs[p['파일']], encoding='utf-8').read() if p['파일'] in fs else ''
        if p['문구'] not in t:
            bad.append(f"바꿀 수 없는 원칙 {p['id']} 문구가 {p['파일']}에 없음: {p['문구']}")
    if not prin.get('원칙'):
        bad.append('principles.json이 비어 있음')
    dup = [k for k, n in collections.Counter(x['id'] for s in ('판정', '질문') for x in cases.get(s, [])).items() if n > 1]
    if dup:
        bad.append(f'시험 번호 중복 {dup}')
    bad += run_cases(cases)
    for n, p in fs.items():
        if n == 'SKILL.md' or n.startswith(('references/', 'data/')) and n.endswith(('.md', '.json')):
            t = open(p, encoding='utf-8').read()
            for h in PII.findall(t):
                bad.append(f'{n}: 개인·업체 정보로 보이는 값')
            for r in set(re.findall(r'\b([a-z]+(?:-[a-z]+)*\.md)\b', t)):
                if not any(x.endswith('/' + r) for x in fs):
                    bad.append(f'{n}: 없는 자료 {r}')
            for r in set(re.findall(r'\b([a-z]+(?:_[a-z]+)*\.py)\b', t)):
                if f'scripts/{r}' not in fs and not r.startswith('test_'):
                    bad.append(f'{n}: 없는 스크립트 {r}')
    pv, pp = last_release(d)
    if pp:
        old = files(pp)
        gone = ids(jload(pp, 'cases.json')) - ids(cases) - {x['id'] for x in cases.get('폐기', []) if x.get('사유') and x.get('승인')}
        if gone:
            bad.append(f'{pv}판에 있던 시험이 사라짐: {sorted(gone)} (폐기에 사유·승인을 적어야 함)')
        op = {(x['id'], x['문구']) for x in jload(pp, 'principles.json').get('원칙', [])}
        lost = op - {(x['id'], x['문구']) for x in prin.get('원칙', [])}
        if lost:
            bad.append(f'원칙이 빠지거나 바뀜: {sorted(lost)} (사용자가 직접 고쳐야 함)')
        chg = [n for n in old if n.startswith('assets/forms/') and (n not in fs or sha(old[n]) != sha(fs[n]))]
        if chg and not form_ok:
            bad.append(f'재단 양식 원본이 바뀜: {chg} (의도한 것이면 --양식변경)')
        miss = [n for n in old if n not in fs]
        if miss:
            note.append(f'{pv}판에서 사라진 파일: {miss}')
        oc = jload(pp, 'criteria.json').get('값', {})
        for k, x in oc.items():
            if k not in crit['값']:
                bad.append(f'기준 값 {k}이(가) 사라짐')
            elif x['값'] != crit['값'][k]['값']:
                hit = [g for g in d['항목'] if g['상태'] == '반영' and not g['판'] and k in g['내용'] + g['재현'] + g['근거']]
                (note if hit else bad).append(f"기준 값 {k}: {x['값']} → {crit['값'][k]['값']}" + ('' if hit else ' (대장에 이 이름이 든 반영 항목이 없음)'))
    known = ids(cases)
    for g in d['항목']:
        if g['상태'] == '반영':
            if not (g['승인'] and g['근거'] and g['출처']):
                bad.append(f"{g['id']}: 승인·출처·근거 없이 반영됨")
            if not g['회귀'] and not g.get('회귀사유'):
                bad.append(f"{g['id']}: 회귀 시험 없음")
            lost = [i for i in g['회귀'] if i not in known and i not in {x['id'] for x in cases.get('폐기', [])}]
            if lost:
                bad.append(f"{g['id']}: 없는 시험 {lost}")
    td = os.path.join(os.path.dirname(BASE), WS, 'tests')
    ts = [n for n in sorted(os.listdir(td) if os.path.isdir(td) else []) if re.fullmatch(r'test_\w+\.py', n)]
    if quick:
        note.append(f'빠른 점검: 시험 파일 {len(ts)}개는 돌리지 않음(새 판을 낼 때는 모두 돈다)')
        ts = []
    env = {**os.environ, 'PYTHONUTF8': '1', 'PTP_GUIDE_CACHE': os.path.join(H, '시험용저장')}
    ps = [(n, subprocess.Popen([sys.executable, '-B', os.path.join(td, n)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', env=env)) for n in ts]     # 함께 돌린다
    for n, p in ps:
        err = p.communicate()[1]
        k = re.search(r'Ran (\d+) tests', err)
        if p.returncode:
            bad.append(n + ' 실패\n' + err[-800:])
        else:
            note.append(f'{n} {k[1] if k else "?"}건 통과')
    note.append(f"판정 시험 {len(cases.get('판정', []))}건, 질문 시험 {len(cases.get('질문', []))}건, 원칙 {len(prin.get('원칙', []))}건")
    return bad, note


def build(dst):
    with zipfile.ZipFile(dst + '.tmp', 'w', zipfile.ZIP_DEFLATED) as z:
        for n, p in sorted(files(BASE).items()):
            z.write(p, 'ptp-contract-guide/' + n)
    with zipfile.ZipFile(dst + '.tmp') as z:
        a = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
    b = {'ptp-contract-guide/' + n: sha(p) for n, p in files(BASE).items()}
    if a != b:
        os.remove(dst + '.tmp')
        die('묶은 파일이 원본과 다릅니다.')
    os.replace(dst + '.tmp', dst)


def copy_to(dst):
    for n, p in files(BASE).items():
        q = os.path.join(dst, n)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        shutil.copy2(p, q)


def is_source():
    return os.path.isdir(os.path.join(os.path.dirname(BASE), WS))


def main():
    ap = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__)
    ap.add_argument('cmd', choices='brief add set list stats questions round watch check release rollback merge init'.split())
    ap.add_argument('pos', nargs='*')
    for k in '종류 내용 재현 찾은이 점검 근거 출처 사실 승인 회귀 회귀사유 사유 요약 질문 새발견'.split():
        ap.add_argument('--' + k, default='')
    for k in ('양식변경', '확인', '빠르게'):
        ap.add_argument('--' + k, action='store_true')
    a = ap.parse_args()
    d = ledger()
    me = jload(BASE, 'version.json').get('판', '0.0.0')
    if a.cmd == 'brief':
        rel = d['판'][-1]['판'] if d['판'] else me
        fresh = [x for x in d['항목'] if x['상태'] in ('확인', '승인') or x['상태'] == '반영' and (ver(x['판']) > ver(me) if x['판'] else not is_source())]
        out = {'이 판': me, '최신 판': rel, '대장': LEDGER if os.path.exists(LEDGER) else '없음(새로 시작)', '원본 폴더': is_source(),
               '바로 쓸 사실(근거 있음, 이 판에 없음)': [{'id': x['id'], '사실': x.get('사실') or x['내용'], '출처': x['출처'], '근거': x['근거']} for x in fresh],
               '담당자 답 대기': [f"{x['id']} {x['내용']}" for x in d['항목'] if x['상태'] == '사람'],
               '승인 전': [f"{x['id']} {x['내용']}" for x in d['항목'] if x['상태'] in ('발견', '확인')], '법령 감시일': d['감시일']}
        if ver(rel) > ver(me):
            out['알림'] = f'설치본이 {me}판입니다. {rel}판 .skill을 다시 설치하도록 알립니다.'
        if not d['감시일'] or (datetime.date.today() - datetime.date.fromisoformat(d['감시일'])).days > 30:
            out['감시'] = '법령 감시가 30일을 넘었거나 처음입니다. 여유가 있으면 watch를 돌립니다.'
        print(json.dumps(out, ensure_ascii=False, indent=1))
    elif a.cmd == 'add':
        if a.종류 not in KINDS or not a.내용 or (a.찾은이 or '자기점검') not in FINDERS:
            die(f'--종류 {"|".join(KINDS)}, --내용, --찾은이 {"|".join(FINDERS)}가 필요합니다.')
        x, fresh = add(d, a.종류, a.내용, a.재현, a.찾은이 or '자기점검', a.점검, a.근거)
        try:
            save(d)
        except OSError:
            print('여기에는 저장할 수 없습니다. 아래를 사용자에게 주고 원본이 있는 곳에서 merge하게 합니다.')
        print(json.dumps(x if fresh else {'이미 있음': x['id'], '재발': x['재발']}, ensure_ascii=False))
    elif a.cmd == 'set':
        if len(a.pos) != 2:
            die('set G-001 상태')
        x, s = find(d, a.pos[0]), a.pos[1]
        clean_text(a.근거, a.승인, a.사유, a.출처, a.사실)
        if s not in NEXT[x['상태']]:
            die(f"{x['상태']} → {s}는 안 됩니다. 가능: {', '.join(NEXT[x['상태']]) or '없음'}")
        x['근거'] = a.근거 or x['근거']
        if s == '확인':
            if a.출처 not in ('원문', '재단확인', '시험') or not x['근거']:
                die('확인에는 --출처 원문|재단확인|시험 과 --근거(조문·확인한 날·시험 이름)가 필요합니다. 짐작은 확인이 아닙니다.')
            if a.출처 == '시험' and x['종류'] not in ('도구', '절차'):
                die('출처 "시험"은 도구·절차에만 씁니다. 규정 내용은 원문이나 재단확인이 있어야 합니다.')
            x['출처'], x['사실'] = a.출처, a.사실 or x['내용']
        elif s == '승인':
            if not a.승인:
                die('--승인 "사용자 날짜: 실제로 한 말"이 필요합니다.')
            x['승인'] = a.승인
        elif s == '반영':
            c = jload(BASE, 'cases.json')
            r = [i for i in a.회귀.split(',') if i]
            miss = [i for i in r if i not in ids(c)]
            if miss or not r and not a.회귀사유:
                die(f'회귀 시험이 필요합니다(없는 번호 {miss}). 시험할 수 없으면 --회귀사유.')
            b = run_cases({'판정': [k for k in c['판정'] if k['id'] in r]})
            if b:
                die('회귀 시험 실패:\n' + '\n'.join(b))
            x['회귀'], x['회귀사유'] = r, a.회귀사유
        elif s in ('보류', '기각', '사람') and not a.사유:
            die('--사유가 필요합니다.')
        x['상태'] = s
        x['이력'].append(f'{today()} {s}' + (f': {a.사유}' if a.사유 else ''))
        save(d)
        print(f"{x['id']} {s}")
    elif a.cmd == 'list':
        for x in d['항목']:
            if not a.pos or x['상태'] in a.pos:
                print(x['id'], x['상태'], x['종류'], x['내용'], f"[{x['판']}]" if x['판'] else '')
    elif a.cmd == 'stats':
        c = collections.Counter
        n = len(d['항목']) or 1
        pts = c(p for x in d['항목'] for p in x['점검'].split(',') if p)
        rep = [k for k, m in pts.items() if m >= 3] + [x['id'] for x in d['항목'] if x.get('재발', 0) >= 2]
        print(json.dumps({'상태': c(x['상태'] for x in d['항목']), '종류': c(x['종류'] for x in d['항목']), '찾은이': c(x['찾은이'] for x in d['항목']),
                          '사용자가 먼저 찾은 비율': f"{100 * sum(x['찾은이'] == '사용자' for x in d['항목']) // n}%", '점검표 항목별': pts,
                          '되풀이(절차를 고칠 때)': rep, '최근 회차': d['회차'][-5:], '판': [r['판'] for r in d['판']]}, ensure_ascii=False, indent=1))
    elif a.cmd == 'questions':
        print(json.dumps(jload(BASE, 'cases.json').get('질문', []), ensure_ascii=False, indent=1))
    elif a.cmd == 'round':
        d['회차'].append({'날짜': today(), '판': me, '질문': a.질문, '새발견': int(a.새발견 or 0)})
        save(d)
        z = [r['새발견'] for r in d['회차'] if r['질문'] == a.질문]
        print('수렴: 같은 질문에서 두 번 이어서 새 발견이 없습니다. 멈춥니다.' if z[-2:] == [0, 0] else f'이 질문의 회차 {len(z)}회, 새 발견 {z}. 한 요청에서 세 번까지만 돕니다.')
    elif a.cmd == 'watch':
        import law_check as lc
        L, fail, new = load('criteria.json')['법령'], [], []
        for (k, c), r in zip(L.items(), lc.fetch_many(list(L.values()))):     # 함께 받는다. 옛 저장본·조회 실패는 '변경 없음'이 아니다
            now = lc.state(c, r)[1]
            if not now:
                fail.append(k)
            elif c['시행'] and now != c['시행']:
                x, fresh = add(d, '개정', f"{k}: 내장 시행일 {c['시행']} → 현행 {now}. 쓰는 조문을 다시 대조", f'law_check.py article "{k}"', '법령감시', 'C6')
                if fresh:
                    new.append(x['id'] + ' ' + x['내용'])
        if len(fail) < len(L):
            d['감시일'] = today()
        save(d)
        print(json.dumps({'대조': len(L) - len(fail), '새 개정': new, '조회 못 함': fail}, ensure_ascii=False, indent=1))
    elif a.cmd == 'check':
        bad, note = check(d, a.양식변경, a.빠르게)
        print(json.dumps({'통과': not bad, '문제': bad, '참고': note}, ensure_ascii=False, indent=1))
        sys.exit(bool(bad))
    elif a.cmd == 'release':
        if not is_source():
            die(f'여기는 설치본입니다. 원본 폴더(옆에 {WS}가 있는 곳)에서 돌립니다.')
        todo = [x for x in d['항목'] if x['상태'] == '반영' and not x['판']]
        if not todo or not a.요약:
            die('새로 반영된 항목과 --요약이 필요합니다.')
        clean_text(a.요약)
        left = [x['id'] for x in d['항목'] if x['상태'] == '승인']
        bad, note = check(d, a.양식변경)
        if bad:
            die('관문에서 멈춤(아무것도 바꾸지 않았음):\n- ' + '\n- '.join(bad))
        n = list(ver(me))
        big = any(x['종류'] in ('빠짐', '틀림', '개정', '확인답변', '양식', '절차') for x in todo)
        nv = f'{n[0]}.{n[1] + 1}.0' if big else f'{n[0]}.{n[1]}.{n[2] + 1}'
        if os.path.exists(os.path.join(REL, nv)):
            die(f'{nv}판이 이미 보관되어 있습니다. version.json을 확인하세요.')
        vj = jload(BASE, 'version.json') or {'판': me, '이력': []}
        vj['판'] = nv
        vj['이력'].append({'판': nv, '날짜': today(), '요약': a.요약, '항목': [x['id'] for x in todo]})
        write(os.path.join(BASE, 'data', 'version.json'), json.dumps(vj, ensure_ascii=False, indent=1) + '\n')
        for x in todo:
            x['판'] = nv
        copy_to(os.path.join(REL, nv))
        out = os.path.join(os.path.dirname(BASE), 'ptp-contract-guide.skill')
        build(out)
        d['판'].append({'판': nv, '날짜': today(), '요약': a.요약})
        save(d)
        print(json.dumps({'판': nv, '파일': out, '반영': [x['id'] for x in todo], '아직 승인만 됨': left, '참고': note}, ensure_ascii=False, indent=1))
    elif a.cmd == 'rollback':
        src = os.path.join(REL, a.pos[0]) if a.pos else ''
        if not a.pos or not re.fullmatch(r'\d+\.\d+\.\d+', a.pos[0]) or not os.path.isdir(src):
            die('보관한 판: ' + ', '.join(sorted(os.listdir(REL)) if os.path.isdir(REL) else []))
        if not is_source() or not a.확인:
            die(f'원본 폴더에서 --확인을 붙여 돌립니다. 지금 내용은 먼저 보관하고 {a.pos[0]}판으로 되돌립니다(사용자에게 먼저 묻습니다).')
        keep = os.path.join(REL, '되돌리기전-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
        copy_to(keep)
        old = files(src)
        for n, p in files(BASE).items():
            if n not in old:
                os.remove(p)
        for n, p in old.items():
            q = os.path.join(BASE, n)
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copy2(p, q)
        for x in d['항목']:
            if x['판'] and ver(x['판']) > ver(a.pos[0]):
                x['이력'].append(f"{today()} {x['판']}판 되돌림, 다시 승인 단계로")
                x['판'], x['상태'] = '', '승인'
        d['판'] = [r for r in d['판'] if ver(r['판']) <= ver(a.pos[0])]
        for v in os.listdir(REL):
            if re.fullmatch(r'\d+\.\d+\.\d+', v) and ver(v) > ver(a.pos[0]):
                os.rename(os.path.join(REL, v), os.path.join(REL, f'되돌림-{v}-' + datetime.datetime.now().strftime('%H%M%S')))
        build(os.path.join(os.path.dirname(BASE), 'ptp-contract-guide.skill'))
        save(d)
        print(f'{a.pos[0]}판으로 되돌렸습니다. 이전 내용: {keep}')
    elif a.cmd == 'merge':
        with open(a.pos[0], encoding='utf-8') as f:
            o = json.load(f)
        n = 0
        for x in (o['항목'] if isinstance(o, dict) and '항목' in o else o if isinstance(o, list) else [o]):
            if x.get('종류') in KINDS and x.get('내용'):
                n += add(d, x['종류'], x['내용'], x.get('재현', ''), x['찾은이'] if x.get('찾은이') in FINDERS else '자기점검', x.get('점검', ''), x.get('근거', ''))[1]
        save(d)
        print(f'{n}건을 발견 상태로 합쳤습니다(확인·승인은 여기서 다시 합니다).')
    elif a.cmd == 'init':
        if not is_source():
            die('원본 폴더에서 돌립니다.')
        p = os.path.join(os.path.expanduser('~'), '.ptp-contract-guide', 'home.txt')
        write(p, os.path.join(os.path.dirname(BASE), WS, 'improve') + '\n')
        os.makedirs(H, exist_ok=True)
        print(f'{p} → {H}')


if __name__ == '__main__':
    main()
