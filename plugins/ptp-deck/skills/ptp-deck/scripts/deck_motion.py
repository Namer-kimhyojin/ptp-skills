#!/usr/bin/env python3
"""ptp-deck 모션 도구 (표준 라이브러리만 사용, 인터넷 접속 없음)

  python deck_motion.py apply <덱.html> [카메라] [세기]   모션 넣기(다시 실행하면 교체, 생략하면 track standard)
      카메라: track(이동, 기본) · dolly(다가감) · orbit(회전) · canvas(지도 이동)
      세기:   calm(차분) · standard(기본) · bold(강하게)
  python deck_motion.py apply <덱.html> none              모션 걷어내기
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'motion'
CAMS, LEVELS = ('track', 'dolly', 'orbit', 'canvas'), ('calm', 'standard', 'bold')

def deck_attr(h, add):
    """본문의 <div id="deck">에 속성을 붙인다(CSS·JS 글자는 건드리지 않게 </head> 뒤에서 첫 번째만)."""
    i = h.index('</head>')
    return h[:i] + re.sub(r'<div id="deck"([^>]*)>', lambda m: '<div id="deck"' + re.sub(r' data-motion(?:-level)?="[^"]*"', '', m.group(1)) + add + '>', h[i:], count=1)

def apply(path, cam='track', level='standard'):
    f = pathlib.Path(path); h = f.read_bytes().decode('utf-8')
    h = re.sub(r'\n?<!--mo-->.*?<!--/mo-->\n?', '', h, flags=re.S)
    h = deck_attr(h, '')
    if cam != 'none':
        if cam not in CAMS or level not in LEVELS: sys.exit(__doc__)
        if 'id="deck"' not in h or 'function show(' not in h: sys.exit('ptp-deck 덱이 아닙니다(CSS·JS를 넣은 뒤 실행하세요)')
        css, js = ((ROOT / n).read_text(encoding='utf-8') for n in ('motion.css', 'motion.js'))
        h = deck_attr(h, ' data-motion="%s" data-motion-level="%s"' % (cam, level))
        i = h.index('</head>'); h = h[:i] + '\n<!--mo--><style id="deck-motion">' + css + '</style><!--/mo-->\n' + h[i:]
        j = h.rindex('</body>'); h = h[:j] + '\n<!--mo--><script>' + js + '</script><!--/mo-->\n' + h[j:]
    f.write_bytes(h.encode('utf-8')); print('모션:', cam, level if cam != 'none' else '', '→', f)

if __name__ == '__main__':
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == 'apply': apply(*a[1:4])
    else: print(__doc__)
