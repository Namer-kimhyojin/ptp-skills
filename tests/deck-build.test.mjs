// ptp-deck: scripts/deck_build.py(조립·엔진 교체)가 내용에 맞는 도구를 넣고, 예전 덱의 엔진만 바꾸는지 확인한다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const SK = 'skills/ptp-deck';
const SCRIPT = join(SK, 'scripts', 'deck_build.py');
const PY = ['python3', 'python'].find((p) => spawnSync(p, ['--version']).status === 0);
const skip = PY ? false : 'python이 없어 건너뜀';
const dir = mkdtempSync(join(tmpdir(), 'deck-build-'));
const read = (rel) => readFileSync(join(SK, rel), 'utf8').replace(/\r\n/g, '\n');

function run(...args) {
  const r = spawnSync(PY, [SCRIPT, ...args], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
  assert.equal(r.status, 0, r.stderr || r.stdout);
  return r.stdout;
}

function deck(name, pages) {
  const p = join(dir, name);
  writeFileSync(p, `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>t</title><style>/*DECK_CSS*/
.local{color:red}</style></head><body><div id="deck" data-transition="fade">${pages}</div>
<script>/*DECK_JS*/</script></body></html>`);
  return p;
}

const PAGE = '<div class="sheet-wrap"><section class="sheet"><h2>제목</h2></section></div>';

test('build: 엔진과 화면 틀을 넣고 내용에 없는 추가 도구는 넣지 않는다', { skip }, () => {
  const p = deck('plain.html', PAGE);
  run('build', p);
  const h = readFileSync(p, 'utf8');
  assert.ok(!h.includes('/*DECK_CSS*/') && !h.includes('/*DECK_JS*/'));
  assert.match(h, /\/\*ptp-engine:css \S+ deck\*\//);
  assert.match(h, /\/\*ptp-engine:js \S+ deck,story-kit\*\//);
  assert.ok(h.includes('<nav class="toolbar"') && h.includes('<nav class="edit-bar"') && h.includes('id="nojs"'));
  assert.ok(h.includes('1 / 1'), '도구 막대의 쪽 수를 맞춘다');
  assert.ok(h.includes(read('assets/deck.js').trimEnd()));
  assert.ok(h.includes('.local{color:red}'), '덱 전용 CSS는 그대로');
});

test('build: 발표 스크립트·디자인 언어·모션·QR이 있으면 해당 도구를 붙인다', { skip }, () => {
  const p = deck('rich.html', '<div class="sheet-wrap"><section class="sheet lg-cine"><h2 data-mo="rise">제목</h2><div class="qr" data-url="https://example.com"></div><aside class="notes"><p>말</p></aside></section></div>');
  run('build', p);
  const h = readFileSync(p, 'utf8');
  assert.match(h, /\/\*ptp-engine:css \S+ deck,languages,motion-kit\*\//);
  assert.match(h, /\/\*ptp-engine:js \S+ deck,motion-kit,story-kit,presenter\*\//);
  assert.match(h, /<script>\/\*ptp-engine:qr \S+ qrcode\*\//);
  assert.ok(h.indexOf('ptp-engine:qr') < h.indexOf('</head>'));
});

test('upgrade: 두 번 해도 결과가 같고 내용은 그대로 둔다', { skip }, () => {
  const p = deck('up.html', '<div class="sheet-wrap"><section class="sheet"><h2>바뀌면 안 되는 글</h2><aside class="notes"><p>대본</p></aside></section></div>');
  run('build', p);
  const a = join(dir, 'up-a.html'), b = join(dir, 'up-b.html');
  run('upgrade', p, '-o', a);
  run('upgrade', a, '-o', b);
  assert.equal(readFileSync(a, 'utf8'), readFileSync(b, 'utf8'));
  const h = readFileSync(a, 'utf8');
  assert.ok(h.includes('바뀌면 안 되는 글') && h.includes('<p>대본</p>') && h.includes('.local{color:red}'));
  assert.equal(h.split('<nav class="toolbar"').length, 2, '도구 막대는 하나');
});

test('upgrade: 경계 표시 없이 엔진을 바로 넣은 예전 덱도 찾아서 바꾼다', { skip }, () => {
  const p = join(dir, 'legacy.html');
  writeFileSync(p, `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>t</title><style>${read('assets/deck.css')}
.local{color:red}</style></head><body><div id="deck">${PAGE}</div>
<script>${read('assets/deck.js')}</script></body></html>`);
  const out = join(dir, 'legacy-up.html');
  run('upgrade', p, '-o', out);
  const h = readFileSync(out, 'utf8');
  assert.match(h, /\/\*ptp-engine:css \S+ deck\*\//);
  assert.match(h, /\/\*ptp-engine:js \S+ deck,story-kit\*\//);
  assert.equal(h.split(':root{').length, read('assets/deck.css').split(':root{').length, 'deck.css가 두 번 들어가지 않는다');
  assert.ok(h.includes('.local{color:red}'));
});

test('배포본(catalog.yaml 없음)에서도 엔진 버전을 지문으로 알아낸다', { skip }, () => {
  const ver = readFileSync(join(SK, 'catalog.yaml'), 'utf8').match(/^version:\s*(\S+)/m)[1];
  for (const plug of ['plugins/ptp-deck/skills/ptp-deck', 'plugins/ptp-all/skills/ptp-deck']) {
    const p = deck('plug.html', PAGE);
    const r = spawnSync(PY, [join(plug, 'scripts', 'deck_build.py'), 'build', p], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
    assert.equal(r.status, 0, r.stderr);
    assert.ok(readFileSync(p, 'utf8').includes('/*ptp-engine:css ' + ver + ' deck*/'), plug + '의 버전이 ' + ver + '이어야 합니다');
  }
});

test('engine-history.json에 지금 엔진 파일의 지문이 있다 (엔진을 고치면 tools/deck_engine_history.py 실행)', () => {
  const hist = JSON.parse(read('assets/engine-history.json'));
  const files = { 'deck.css': 'assets/deck.css', 'deck.js': 'assets/deck.js', 'presenter.js': 'assets/extras/presenter.js',
    'motion-kit.js': 'assets/extras/motion-kit.js', 'story-kit.js': 'assets/extras/story-kit.js', 'languages.css': 'assets/extras/languages.css',
    'scenes.css': 'assets/extras/scenes.css', 'bg-loop.js': 'assets/extras/bg-loop.js', 'motion-kit.css': 'assets/extras/motion-kit.css' };
  for (const [f, rel] of Object.entries(files)) {
    const s = read(rel).trimEnd();
    assert.ok(hist.some((e) => e.f === f && e.n === s.length && e.h === s.slice(0, 80) && e.t === s.slice(-80)), `${f} 지문이 없습니다`);
  }
});

test('build: 디자인 시안 파일(body.compare)은 시안 자리표시를 채우고 도구 막대는 넣지 않는다', { skip }, () => {
  const p = join(dir, 'mock.html');
  writeFileSync(p, `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>t</title><style>/*DECK_CSS*/
/*LANG_CSS*/
/*MOTION_CSS*/
/*STYLE_CSS*/
/*CMP_CSS*/</style></head><body class="compare"><section class="variant">${PAGE}</section>
<script>/*CMP_JS*/
/*MOTION_JS*/</script></body></html>`);
  const out = run('build', p);
  const h = readFileSync(p, 'utf8');
  assert.ok(!/\/\*[A-Z_]+\*\//.test(h), '자리표시가 남지 않는다: ' + out);
  assert.ok(h.includes('function fitAll()') && h.includes('.variant-sheets{'), '시안 CSS·JS');
  assert.ok(!h.includes('<nav class="toolbar"'), '도구 막대는 넣지 않는다');
});

test('도움말(-h)과 없는 파일은 오류 추적 없이 안내한다', { skip }, () => {
  assert.match(run('build', '-h'), /조립 도구/);
  const r = spawnSync(PY, [SCRIPT, 'build', join(dir, 'none.html')], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
  assert.notEqual(r.status, 0);
  assert.ok(!r.stderr.includes('Traceback') && r.stderr.includes('파일이 없습니다'));
});
