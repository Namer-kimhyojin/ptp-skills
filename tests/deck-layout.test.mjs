// ptp-deck: 레이아웃 자산뱅크(assets/layouts/bank.html · extras/layouts.css · scripts/deck_layout.py)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const SK = 'skills/ptp-deck';
const env = { ...process.env, PYTHONIOENCODING: 'utf-8' };
const PY = ['python3', 'python'].find((p) => spawnSync(p, ['--version']).status === 0);
const skip = PY ? false : 'python 없음';
const dir = mkdtempSync(join(tmpdir(), 'deck-ly-'));
const run = (...a) => { const r = spawnSync(PY, [join(SK, 'scripts', 'deck_layout.py'), ...a], { encoding: 'utf8', env }); assert.equal(r.status, 0, r.stderr); return r.stdout; };
const bank = readFileSync(join(SK, 'assets', 'layouts', 'bank.html'), 'utf8');
const css = readFileSync(join(SK, 'assets', 'extras', 'layouts.css'), 'utf8');

test('배치마다 id·구조·뼈대·예시 값이 있고, 쓰는 ly- 클래스는 모두 CSS에 있다', () => {
  const T = [...bank.matchAll(/<template ([^>]*)>([\s\S]*?)<\/template>/g)];
  assert.ok(T.length >= 30, '배치 30가지 이상');
  const ids = new Set();
  for (const [, a, body] of T) {
    const id = a.match(/data-id="([^"]+)"/)[1];
    assert.ok(!ids.has(id), '중복 ' + id); ids.add(id);
    assert.match(a, /data-struct="(하나|수치|나열|대조|과정|확장|설명)"/, id);
    JSON.parse(body.match(/<script type="application\/json">([\s\S]*?)<\/script>/)[1]);
    for (const c of body.matchAll(/class="([^"{]*)"/g)) for (const k of c[1].split(/\s+/)) if (k.startsWith('ly-')) assert.ok(css.includes('.' + k), `${id}: .${k}`);
  }
  for (const f of ['ly-side', 'ly-band', 'ly-cap', 'ly-center', 'ly-foot', 'ly-media']) assert.ok(css.includes('.sheet.' + f), f);
  assert.ok(css.includes('[data-orient="portrait"] .sheet.ly-band'), '세로형 뼈대');
});

test('fill: JSON으로 쪽을 채우고 data-layout·쪽 번호·글자 바꿈을 넣는다', { skip }, () => {
  const p = join(dir, 'p.json');
  writeFileSync(p, JSON.stringify([{ layout: 'vs', section: '02', name: '변화', h2: '절차가 <em>3단계</em>로', a: { l: '전', t: 'A&B', items: [{ t: '방문' }] }, b: { l: '후', t: '온라인', items: [{ t: '누리집' }] } },
    { layout: 'tree', section: '01', name: '체계', h2: '체계', root: { t: '주관', p: '총괄' }, items: [{ t: '가' }, { t: '나' }, { t: '다' }, { t: '라' }] }]));
  const h = run('fill', p, '--start', '7', '--total', '14', '--org', '기관 · 시험');
  assert.match(h, /<section class="sheet" id="p7" data-layout="vs" aria-label="7쪽: 절차가 3단계로">/);
  assert.ok(h.includes('<h2>절차가 <em>3단계</em>로</h2>') && h.includes('A&amp;B') && h.includes('07 / 14') && h.includes('08 / 14'));
  assert.ok(h.includes('style="--n:4"'), '항목 수');
  assert.ok(!/\{\{/.test(h), '남은 틀 없음');
});

test('pick은 구조를 지키고 덱에서 쓴 배치를 뒤로 미루며, gallery는 시안으로 조립된다', { skip }, () => {
  const g = join(dir, 'g.html');
  run('gallery', '-o', g);
  const h = readFileSync(g, 'utf8');
  assert.ok(h.includes('.sheet.ly-side') && h.includes('body.compare') && !/\/\*[A-Z_]+\*\//.test(h), 'CSS 붙음');
  assert.ok((h.match(/data-layout="/g) || []).length >= 30);
  const d = join(dir, 'd.html');
  writeFileSync(d, '<div id="deck"><div class="sheet-wrap"><section class="sheet" data-layout="vs"></section></div><div class="sheet-wrap"><section class="sheet ly-center" data-layout="venn"></section></div></div>');
  const out = run('pick', '--struct', '대조', '--deck', d, '-k', '4', '--seed', '1');
  const rows = out.split('\n').filter((l) => /^\s{2}\S/.test(l)).map((l) => l.trim().split(/\s+/)[0]);
  assert.deepEqual(rows.slice(-2).sort(), ['venn', 'vs'], '쓴 배치는 뒤로');
  const p = run('gallery', '-o', join(dir, 'p.html'), '--orient', 'portrait');
  assert.match(p, /배치 \d+가지/);
  assert.ok(readFileSync(join(dir, 'p.html'), 'utf8').includes('data-orient="portrait"'));
});

test('컨셉: concepts.json의 배치·언어가 실제로 있고, concepts·--concept·--lang이 동작한다', { skip }, () => {
  const C = JSON.parse(readFileSync(join(SK, 'assets', 'concepts.json'), 'utf8')).concepts;
  const lang = readFileSync(join(SK, 'assets', 'extras', 'languages.css'), 'utf8');
  const ids = new Set([...bank.matchAll(/data-id="([^"]+)"/g)].map((m) => m[1]));
  assert.deepEqual(Object.keys(C), ['report', 'magazine', 'stage', 'tile']);
  for (const [k, c] of Object.entries(C)) {
    for (const l of c.layouts) assert.ok(ids.has(l), `${k}: ${l}`);
    for (const l of Object.keys(c.langs)) assert.ok(lang.includes('.' + l), `${k}: ${l}`);
    for (const f of c.frames) assert.ok(f === '' || css.includes('.sheet.' + f), `${k}: ${f}`);
  }
  assert.ok(ids.has('journey-route'), '여정형의 대표 배치');
  assert.match(css, /\.ly-route>div\{display:grid/, '여정 길: 마디마다 제 칸(번호와 글이 같은 칸)');
  const o = join(dir, 'c.html'); run('concepts', '-o', o);
  const h = readFileSync(o, 'utf8');
  assert.equal((h.match(/<section class="variant"/g) || []).length, 6, '컨셉 넷, 언어 여섯');
  for (const l of ['lg-policy', 'lg-dash', 'lg-edit', 'lg-swiss', 'lg-cine', 'lg-bento']) assert.ok(h.includes('class="sheet ' + l), l);
  const g = join(dir, 'g.html'); run('gallery', '-o', g, '--concept', 'stage');
  const gh = readFileSync(g, 'utf8');
  assert.ok(gh.includes('class="sheet lg-cine') && !gh.includes('data-layout="bento-kpi"'), '그 컨셉의 배치만, 그 언어로');
  assert.match(run('pick', '--struct', '하나', '--concept', '잡지형', '-k', '1'), /foot-hero|hero-number|center-quote/);
});
