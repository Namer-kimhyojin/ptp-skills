"""HTML 보고서 검사: 쪽별 채움, PDF 쪽수, 쪽별 PNG, 편집모드 동작.

  python measure.py 보고서.html            → 쪽별 내용 하단·여유, PDF 쪽수, 쪽별 PNG
  python measure.py 보고서.html --edit     → 편집→임시저장→저장(다운로드)→재로드→원본 복원까지 실제 테스트

playwright가 필요하다(pip install playwright). 내장 브라우저가 맞지 않으면 설치된 Edge·Chrome을 쓴다.
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def launch(p):
    for kw in ({}, {'channel': 'msedge'}, {'channel': 'chrome'}):
        try:
            return p.chromium.launch(**kw)
        except Exception:
            continue
    raise SystemExit('브라우저를 열지 못했습니다: playwright install chromium 또는 Edge·Chrome 설치 필요')


def measure(f):
    with sync_playwright() as p:
        b = launch(p)
        pg = b.new_page(viewport={'width': 900, 'height': 1200})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_load_state('networkidle')
        pg.wait_for_timeout(500)
        res = pg.evaluate('''() => [...document.querySelectorAll('.page')].map(s => {
            const r = s.getBoundingClientRect(); let m = 0;
            s.querySelectorAll('.p, table, .titlebox, .sumbox, .ttl, .unit, .refbox, .att-head, .att-title').forEach(e => {
                m = Math.max(m, e.getBoundingClientRect().bottom - r.top); });
            return {bottom: Math.round(m), limit: Math.round(r.height * (297 - 25) / 297)};
        })''')
        fonts = pg.evaluate("() => [document.fonts.check('11pt Pretendard'), document.fonts.check('11pt \"Noto Serif KR\"')]")
        for i, r in enumerate(res, 1):
            gap = r['limit'] - r['bottom']
            state = '넘침' if gap < 0 else ('여유 큼(채우기 필요)' if gap > 40 else '적정')
            print('쪽 %d: 내용 하단 %d / 한계 %d → 여유 %dpx  %s' % (i, r['bottom'], r['limit'], gap, state))
        print('글꼴 적용(Pretendard, Noto Serif KR):', fonts)
        pg.emulate_media(media='print')
        pdf = f.with_suffix('.pdf')
        pg.pdf(path=str(pdf), prefer_css_page_size=True, print_background=True)
        pg.emulate_media(media='screen')
        for i, loc in enumerate(pg.locator('.page').all(), 1):
            loc.screenshot(path=str(f.with_name('%s-page-%d.png' % (f.stem, i))))
        n = len(re.findall(rb'/Type\s*/Page[^s]', pdf.read_bytes()))
        print('PDF 쪽수:', n, '(HTML 쪽 %d)' % len(res), '| JS 오류:', errs or '없음')
        b.close()


def edit_test(f):
    html = f.read_text(encoding='utf-8')
    key = re.search(r"var KEY='([^']*)'", html).group(1)
    with sync_playwright() as p:
        b = launch(p)
        ctx = b.new_context(accept_downloads=True)
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: d.accept())
        pg.goto(f.as_uri())
        pg.wait_for_timeout(400)
        ok = []
        ok.append(('불러온 직후 편집 꺼짐', pg.locator('[contenteditable]').count() == 0))
        pg.click('#bEdit')
        ok.append(('편집 모드 켜짐', pg.locator('[contenteditable]').count() > 0))
        t = pg.locator('.titlebox')
        t.click(); pg.keyboard.press('End'); pg.keyboard.type(' (수정)')
        ok.append(('임시저장', '(수정)' in (pg.evaluate('k => localStorage.getItem(k)', key) or '')))
        with pg.expect_download() as d:
            pg.click('#bSave')
        out = f.with_name(f.stem + '_saved_test.html')
        d.value.save_as(str(out))
        s = out.read_text(encoding='utf-8')
        ok.append(('저장본에 수정 반영', '(수정)' in s))
        ok.append(('저장본에 편집 속성 없음', 'contenteditable="' not in s))
        ok.append(('저장본 DOCTYPE', s.startswith('<!DOCTYPE html>\n')))
        out.unlink()
        pg.reload(); pg.wait_for_timeout(300)
        ok.append(('재로드 후 수정 유지', '(수정)' in pg.locator('.titlebox').inner_text()))
        pg.click('#bReset'); pg.wait_for_timeout(500)
        ok.append(('원본 복원', '(수정)' not in pg.locator('.titlebox').inner_text()))
        ok.append(('JS 오류 없음', not errs))
        for name, v in ok:
            print('%s %s' % ('통과' if v else '실패', name))
        b.close()
        if not all(v for _, v in ok):
            sys.exit(1)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    path = Path(sys.argv[1]).resolve()
    if '--edit' in sys.argv:
        edit_test(path)
    else:
        measure(path)
