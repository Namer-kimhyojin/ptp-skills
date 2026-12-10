// ptp-deck: 세로형 CSS, 효과 미리보기(deck_effects.py), 시안의 배경 루프 자동 첨부, 질문 규칙을 확인한다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const SK = 'skills/ptp-deck';
const env = { ...process.env, PYTHONIOENCODING: 'utf-8' };
const PY = ['python3', 'python'].find((p) => spawnSync(p, ['--version']).status === 0);
const PW = PY && spawnSync(PY, ['-c', 'import playwright'], { env }).status === 0;
const dir = mkdtempSync(join(tmpdir(), 'deck-fx-'));
const css = readFileSync(join(SK, 'assets', 'deck.css'), 'utf8');
const md = readFileSync(join(SK, 'SKILL.md'), 'utf8');

const sheet = (cls, h2, main, extra = '') => `<div class="sheet-wrap"><section class="sheet ${cls}"${extra}><header><span class="section-number">01</span></header><h2>${h2}</h2><main>${main}</main><footer><span>기관 · 자료</span><span>01 / 03</span></footer></section></div>`;
const mock = (attrs) => `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>시험 — 디자인 시안</title><style>/*DECK_CSS*/
/*LANG_CSS*/
/*MOTION_CSS*/
/*STYLE_CSS*/
/*CMP_CSS*/</style></head><body class="compare"><header class="cmp-top"><h1>시험</h1></header>
<section class="variant" ${attrs}><div class="variant-head"><b>A안</b><span>시험</span></div><div class="variant-sheets">${sheet('cover', '표지', '')}${sheet('lg-swiss', '생산성 21.4% 증가', '<div class="metrics"><div class="metric" data-mo="rise"><span>생산성</span><strong>21.4<small>%</small></strong></div></div>')}${sheet('lg-swiss', '불량률 27% 감소', '<div class="two-cols"><div class="card"><h3>전</h3><p>2.6%</p></div><div class="card"><h3>후</h3><p>1.9%</p></div></div>')}</div></section>
<script>/*CMP_JS*/
/*MOTION_JS*/</script></body></html>`;

test('세로형: deck.css(=SKILL.md)가 data-orient="portrait"에서 두 칸을 쌓고, SKILL.md에 크기·질문이 있다', () => {
  assert.match(css, /\[data-orient="portrait"\] :is\(\.two-cols,[^)]*\.split[^)]*\.summary,\.ba\)\{grid-template-columns:1fr\}/);
  assert.ok(md.includes('A4 세로 `210mm × 297mm`') && md.includes('9:16 세로 `190mm × 338mm`'));
  assert.ok(md.includes('사용자에게 묻는 것은 **세 번까지**다') && md.includes('보기 4개까지'), '질문 규칙');
  assert.ok(md.includes('**③ 효과 선택.**') && md.includes('scripts/deck_effects.py'), '효과 질문');
  for (const q of ['형식', '방향·비율']) assert.ok(md.includes(`| ${q} |`), q);
});

test('시안에 data-loop가 있으면 deck_build가 배경 루프 코드를 붙인다', { skip: PY ? false : 'python 없음' }, () => {
  const p = join(dir, 'loop-시안.html');
  writeFileSync(p, mock('style="--sw:297mm;--sh:210mm"').replace('<section class="sheet cover"', '<section class="sheet cover" data-loop="waves"'));
  assert.equal(spawnSync(PY, [join(SK, 'scripts', 'deck_build.py'), 'build', p], { env }).status, 0);
  const h = readFileSync(p, 'utf8');
  assert.ok(h.includes('.bg-loop') && /querySelectorAll\('\.sheet\[data-loop\]'\)/.test(h));
});

test('deck_effects: 고른 안의 쪽으로 T1~T6·E1~E4·B0~B11 카드를 만들고 배경 루프 11개가 돈다', { skip: PY ? false : 'python 없음' }, () => {
  const p = join(dir, 'fx-시안.html');
  writeFileSync(p, mock('data-orient="portrait" data-density="2" style="--sw:210mm;--sh:297mm;--blue:#5B3FA0"'));
  assert.equal(spawnSync(PY, [join(SK, 'scripts', 'deck_build.py'), 'build', p], { env }).status, 0);
  const r = spawnSync(PY, [join(SK, 'scripts', 'deck_effects.py'), p, '--pick', 'A'], { encoding: 'utf8', env });
  assert.equal(r.status, 0, r.stderr);
  const o = join(dir, 'fx-효과.html'), h = readFileSync(o, 'utf8');
  for (const c of ['T1', 'T6', 'E1', 'E2', 'E3', 'E4', 'B0', 'B11']) assert.ok(h.includes(`<b>${c} · `), c);
  assert.ok(h.includes('class="fx-grid portrait"'), '세로 시안은 세로 격자');
  assert.equal((h.match(/<section class="sheet[^"]*" data-loop="/g) || []).length, 11);
  const e1 = h.slice(h.indexOf('data-enter="none"'), h.indexOf('data-enter="enter"'));
  assert.ok(e1.length > 0 && !e1.includes('data-mo='), 'E1에는 data-mo 없음');
  assert.ok(h.slice(h.indexOf('data-enter="mo"')).includes('data-mo="rise"'), 'E4는 data-mo 그대로');
  if (!PW) return;
  const s = spawnSync(PY, ['-c', `import sys,pathlib
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    try: b=p.chromium.launch()
    except Exception: b=p.chromium.launch(channel='msedge')
    g=b.new_page(); e=[]; g.on('pageerror',lambda x:e.append(str(x)))
    g.goto(pathlib.Path(sys.argv[1]).resolve().as_uri()); g.wait_for_timeout(1500)
    print(len(e), g.eval_on_selector_all('canvas.bg-loop','x=>x.length'), g.eval_on_selector_all('.variant[data-enter] .play','x=>x.length')); b.close()`, o], { encoding: 'utf8', env, timeout: 120000 });
  if (s.status !== 0 && /Executable doesn't exist|channel/.test(s.stderr)) return;
  assert.equal(s.status, 0, s.stderr);
  const [errs, loops, plays] = s.stdout.trim().split(/\s+/).map(Number);
  assert.equal(errs, 0); assert.equal(loops, 11); assert.equal(plays, 3, 'E2·E3 다시 보기 + E4 연출 미리보기');
});
