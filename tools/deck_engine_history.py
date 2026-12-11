#!/usr/bin/env python3
"""ptp-deck 엔진 지문 만들기 (저장소 관리용, git 필요)

지난 버전의 엔진 파일(deck.css·deck.js·추가 도구·SKILL.md의 CSS·JS 블록)마다
앞 80자·뒤 80자·길이를 skills/ptp-deck/assets/engine-history.json에 적는다.
deck_build.py upgrade가 이 지문으로 예전에 만든 덱 안의 엔진 위치를 찾아 최신으로 바꾼다.

  python tools/deck_engine_history.py
"""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SK = 'skills/ptp-deck'
FILES = {  # 지문 이름: 저장소 경로(지금 경로, 예전 경로)
    'deck.css': ['assets/deck.css'], 'deck.js': ['assets/deck.js'],
    'languages.css': ['assets/extras/languages.css'], 'motion-kit.css': ['assets/extras/motion-kit.css'],
    'bg-loop.css': ['assets/extras/bg-loop.css'], 'scenes.css': ['assets/extras/scenes.css'], 'layouts.css': ['assets/extras/layouts.css'], 'visuals.css': ['assets/extras/visuals.css'],
    'motion-kit.js': ['assets/extras/motion-kit.js'], 'bg-loop.js': ['assets/extras/bg-loop.js'],
    'story-kit.js': ['assets/extras/story-kit.js'], 'presenter.js': ['assets/extras/presenter.js'],
    'qrcode.js': ['assets/vendor/qrcode.js'],
}
SKILL_PATHS = ['skills/ptp-deck/SKILL.md', 'plugins/ptp-all/skills/ptp-deck/SKILL.md', 'plugins/ptp-all/skills/tp-presentation-deck/SKILL.md', 'skills/tp-presentation-deck/SKILL.md']
H = 80


def git(*a):
    return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, check=False).stdout


def show(c, p):
    b = git('show', f'{c}:{p}')
    return b.decode('utf-8', 'replace').replace('\r\n', '\n') if b else None


def version(c):
    t = show(c, f'{SK}/catalog.yaml') or ''
    m = re.search(r'^version:\s*(\S+)', t, re.M)
    return m.group(1) if m else ''


def block(md, head, lang):
    i = md.find('\n' + head)
    if i < 0: return None
    m = re.compile(r'```' + lang + r'\n(.*?)\n```', re.S).search(md, i)
    return m.group(1) + '\n' if m else None


def main():
    seen, out = set(), []

    def add(name, text, v, force=False):
        s = text.rstrip()
        if len(s) < 2 * H: return
        if (name, s) in seen:
            if force:  # 지금 파일과 같은 내용이면 지금 버전으로 적는다(배포본은 이 값으로 버전을 안다)
                for e in out:
                    if e['f'] == name and e['n'] == len(s) and e['h'] == s[:H] and e['t'] == s[-H:]: e['v'] = v
            return
        seen.add((name, s)); out.append({'f': name, 'v': v, 'n': len(s), 'h': s[:H], 't': s[-H:]})

    for name, rels in FILES.items():
        for rel in rels:
            for c in git('log', '--all', '--format=%H', '--', f'{SK}/{rel}').decode().split():
                t = show(c, f'{SK}/{rel}')
                if t: add(name, t, version(c))
    cur = re.search(r'^version:\s*(\S+)', (ROOT / SK / 'catalog.yaml').read_text(encoding='utf-8'), re.M).group(1)
    for name, rels in FILES.items():  # 아직 커밋하지 않은 지금 파일
        f = ROOT / SK / rels[0]
        if f.exists(): add(name, f.read_bytes().decode('utf-8').replace('\r\n', '\n'), cur, True)
    for p in SKILL_PATHS:
        for c in git('log', '--all', '--format=%H', '--', p).decode().split():
            md = show(c, p)
            if not md: continue
            for name, head, lang in (('deck.css', '### CSS', 'css'), ('deck.js', '### JS', 'js')):
                b = block(md, head, lang)
                if b: add(name, b, version(c))
    out.sort(key=lambda e: (e['f'], e['v'], e['n']))
    dst = ROOT / SK / 'assets' / 'engine-history.json'
    dst.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(out)}개 지문 →', dst.relative_to(ROOT))


if __name__ == '__main__':
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    main()
