#!/usr/bin/env python
"""국가법령정보센터 현행 확인 (인증 불필요, 표준 라이브러리)
  python law_check.py status [지방계약법 시행령 ...]     내장 기준의 시행일과 현행 시행일 대조(이름 생략 시 전부)
  python law_check.py article "지방계약법 시행령" 30 "32의2"   현행 조문 보기(여러 조를 한 번에)
  python law_check.py find "지방계약법 시행령" 사전공개 "10일"      낱말이 든 줄을 조 번호와 함께 찾기
받은 본문은 그날 하루 저장해 다시 받지 않는다(--새로 로 무시). 통신이 끊기면 3번까지 다시 시도하고,
그래도 안 되면 전에 받은 저장본을 "현행 미확인"으로 표시해 보여 준다. 저장 위치: PTP_GUIDE_CACHE 또는 ~/.ptp-contract-guide/cache
목록에 없는 법령은 정식 이름 + --kind 법령|행정규칙|자치법규 로 조회한다.
포항시 자치법규는 정식 이름(가운뎃점 ㆍ 포함)이 정확해야 하고, 훈령 일부와 첨부파일로만 실린 예규는 조회되지 않는다."""
import argparse, concurrent.futures, datetime, hashlib, html, os, re, sys, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ptp_common import load, json

H = 'https://www.law.go.kr'


CACHE = os.environ.get('PTP_GUIDE_CACHE') or os.path.join(os.path.expanduser('~'), '.ptp-contract-guide', 'cache')
TRIES, WAIT = 3, 1.5      # 통신 실패 때 다시 시도하는 횟수와 간격(초, 회차마다 늘어남)


def _get(u, timeout=12):
    r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(r, timeout=timeout) as f:
        return f.read().decode('utf-8', 'ignore')


def get(u, timeout=12):
    for i in range(TRIES):
        try:
            return _get(u, timeout)
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 404, 410) or i == TRIES - 1:      # 없는 주소는 다시 해도 같다. 403·429·5xx는 잠깐 막힌 것일 수 있어 다시 한다
                raise
        except (OSError, ValueError):               # URLError·시간초과·SSL·연결 끊김
            if i == TRIES - 1:
                raise
        time.sleep(WAIT * (i + 1))


def clean(b):
    b = re.sub(r'(?s)<(script|style).*?</\1>', '', b)
    b = re.sub(r'(?i)<br ?/?>|</p>|</div>|</tr>|</li>', '\n', b)
    b = html.unescape(re.sub(r'<[^>]+>', ' ', b))
    return re.sub(r'\n\s*\n+', '\n', re.sub(r'[ \t\xa0\r]+', ' ', b))


def eff(text):
    m = re.search(r'\[시행 (\d+)\. ?(\d+)\. ?(\d+)\.?', text)
    return '%s-%02d-%02d' % (m[1], int(m[2]), int(m[3])) if m else None


def fetch(kind, name):
    w = get(f'{H}/{urllib.parse.quote(kind)}/{urllib.parse.quote(name.replace(" ", ""))}')
    if kind == '자치법규':
        m = re.search(r'ordinSeq[^>]*value="([0-9]+)"', w)
        if not m:
            return None
        b = get(f'{H}/LSW/ordinInfoR.do?ordinSeq={m[1]}&vSct=*')
    elif kind == '법령':
        m = re.search(r'id="lsiSeq" value="(\d+)"', w)
        e = eff(w)
        if not m or not e:
            return None
        b = get(f'{H}/LSW/lsInfoR.do?lsiSeq={m[1]}&efYd={e.replace("-", "")}&chrClsCd=010202&urlMode=lsInfoP&viewCls=lsInfoR&ancYnChk=0')
    else:
        m = re.search(r'admRulSeq[^>]*value="(\d+)"', w) or re.search(r'admRulSeq=(\d+)', w)
        if not m:
            return None
        b = get(f'{H}/LSW/admRulInfoR.do?admRulSeq={m[1]}&urlMode=admRulLsInfoP&vSct=*')
    t = clean(b)
    return {'시행': eff(t) or eff(w), '본문': t, 'url': f'{H}/{kind}/{name.replace(" ", "")}'}


def article(t, no):
    no = re.sub(r'^제|조$', '', no)
    m = re.fullmatch(r'(\d+)(?:조?의(\d+))?', no)
    if not m:      # 별표·서식·부칙은 조가 아니다
        return None
    lab = f'제{m[1]}조' + (f'의{m[2]}' if m[2] else '')
    i = re.search(r'\n ?%s\s*\(' % lab, t)
    if not i:
        return None
    j = re.search(r'\n ?제\d+조(?:의\d+)?\s*\(', t[i.end():])
    return t[i.start():i.end() + (j.start() if j else 4000)].strip()


def pick(L, n, kind):
    if n in L:
        return L[n]
    for c in L.values():     # 정식 이름으로 물어도 내장 목록을 쓴다
        if c['name'].replace(' ', '') == n.replace(' ', ''):
            return c
    return {'kind': '자치법규' if n.startswith('포항시') else kind, 'name': n, '시행': ''}


def _path(c):
    k = hashlib.sha1(f"{c['kind']}|{c['name'].replace(' ', '')}".encode()).hexdigest()[:16]
    return os.path.join(CACHE, k + '.json')


def _saved(c):
    try:
        with open(_path(c), encoding='utf-8') as f:
            r = json.load(f)
        return r if r.get('본문') and r.get('받은날') else None
    except (OSError, ValueError):
        return None


def _keep(c, r):
    try:
        os.makedirs(CACHE, exist_ok=True)
        p = _path(c)
        with open(p + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(r, f, ensure_ascii=False)
        os.replace(p + '.tmp', p)
    except OSError:
        pass                                        # 저장 못 하는 곳에서는 그냥 매번 받는다


def fetch2(c, fresh=False):
    """본문을 준다. 오늘 받은 저장본이 있으면 그것을, 통신이 안 되면 옛 저장본을 '낡음' 표시와 함께."""
    old = _saved(c)
    if old and not fresh and old['받은날'] == datetime.date.today().isoformat():
        return old
    try:
        r = fetch(c['kind'], c['name'])
        if (not r or not r['시행']) and c['kind'] != '자치법규':
            r = fetch('행정규칙' if c['kind'] == '법령' else '법령', c['name']) or r
    except Exception:
        if old:
            return {**old, '낡음': True}
        raise
    if r and r['시행']:
        r['받은날'] = datetime.date.today().isoformat()
        _keep(c, r)
    return r


def fetch_many(cs, workers=5, fresh=False):
    """여러 법령을 함께 받는다. 결과는 같은 순서의 본문 또는 Exception."""
    def one(c):
        try:
            return fetch2(c, fresh)
        except Exception as e:
            return e
    with concurrent.futures.ThreadPoolExecutor(max(1, min(workers, len(cs) or 1))) as ex:
        return list(ex.map(one, cs))


def state(c, r, err=None):
    """(상태 문장, 현행 시행일 또는 None). 통신 실패와 옛 저장본은 '변경 없음'이 아니다."""
    if isinstance(r, Exception):
        r, err = None, r
    if err:
        return f'현행 미확인(조회 실패: {type(err).__name__})', None
    if not r or not r['시행']:
        return '현행 미확인(찾지 못함)', None
    if r.get('낡음'):
        return f"현행 미확인(조회 실패). {r['받은날']}에 받은 저장본의 시행일은 {r['시행']}", None
    now = r['시행']
    return ('현행 확인(내장 시행일 없음)' if not c['시행'] else '변경 없음' if now == c['시행'] else '개정됨: 해당 조문을 다시 확인'), now


def find(t, word, limit=20):
    """낱말이 든 줄을 '제○조 | 줄' 꼴로"""
    out, lab = [], ''
    for line in t.split('\n'):
        m = re.match(r' ?(제\d+조(?:의\d+)?)\s*\(', line)
        if m:
            lab = m[1]
        if word in line:
            out.append(f'{lab or "(조 번호 없음)"} | {line.strip()[:260]}')
            if len(out) >= limit:
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['status', 'article', 'find'])
    ap.add_argument('names', nargs='*')
    ap.add_argument('--kind', default='법령')
    ap.add_argument('--새로', action='store_true', help='저장본을 쓰지 않고 다시 받는다')
    a = ap.parse_intermixed_args()
    cfg = load('criteria.json')
    L = cfg['법령']
    if a.cmd == 'status':
        out, ns = [], a.names or list(L)
        cs = [pick(L, n, a.kind) for n in ns]
        for n, c, r in zip(ns, cs, fetch_many(cs, fresh=a.새로)):
            st, now = state(c, r)
            out.append({'법령': n, '내장 시행일': c['시행'], '현행 시행일': now, '상태': st})
        print(json.dumps({'기준 확인일': cfg['확인일'], '결과': out}, ensure_ascii=False, indent=1))
        return
    n, arts = (a.names + [''])[0], a.names[1:]
    c = pick(L, n, a.kind)
    if not a.names:
        ap.error('법령 이름이 필요합니다.')
    try:
        r = fetch2(c, a.새로)
    except Exception as e:
        print(f'현행 미확인(조회 실패: {type(e).__name__}). 내장 자료의 확인일은 {cfg["확인일"]}입니다.')
        sys.exit(2)
    if not r:
        print('현행 미확인(법령을 찾지 못함). 정식 이름인지 확인하고, 법 이름이 바뀌었을 수 있으니 국가법령정보센터에서 핵심 낱말로 현행 이름을 찾아 다시 조회합니다.')
        sys.exit(2)
    print(f'{n} [시행 {r["시행"]}] {r["url"]}' + (f'\n! 조회 실패: {r["받은날"]}에 받은 저장본입니다. "현행 미확인, {r["받은날"]} 기준"이라고 밝히고 씁니다.' if r.get('낡음') else ''))
    if a.cmd == 'find':
        for x in arts:
            hit = find(r['본문'], x)
            print(f'\n[{x}] {len(hit)}줄' + ('' if hit else ' (본문에 없음: 첨부·별표일 수 있음)'))
            print('\n'.join(hit))
        return
    for x in arts:
        print('\n' + (article(r['본문'], x) or (f'{x}: 별표·서식은 조문 본문에 실려 있지 않아 article로 볼 수 없습니다. find로 낱말을 찾거나 국가법령정보센터의 법령별표서식 화면에서 확인하고, 못 보면 "확인 필요"로 둡니다.' if re.search('별표|서식|별지', x) else f'{x}: 조 번호로 읽을 수 없거나 본문에서 찾지 못함(25, 25의2, 제25조처럼 적습니다. 첨부·별표일 수 있음)')))


if __name__ == '__main__':
    main()
