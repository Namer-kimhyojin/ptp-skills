// ptp-deck: 비주얼 소재(assets/visuals.json · extras/visuals.css · scripts/deck_visual.py)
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
const dir = mkdtempSync(join(tmpdir(), 'deck-vs-'));
const run = (...a) => spawnSync(PY, [join(SK, 'scripts', 'deck_visual.py'), ...a], { encoding: 'utf8', env });
const ok = (...a) => { const r = run(...a); assert.equal(r.status, 0, r.stderr); return r.stdout; };
const V = JSON.parse(readFileSync(join(SK, 'assets', 'visuals.json'), 'utf8')).visuals;
const css = readFileSync(join(SK, 'assets', 'extras', 'visuals.css'), 'utf8');

test('소재는 10종(코드 4 · 그림 6)이고, 그림 소재는 화풍 문장이 있다', () => {
  const k = Object.keys(V);
  assert.equal(k.length, 10);
  assert.deepEqual(k.filter((x) => V[x].kind === 'code'), ['type', 'geo', 'plane', 'data']);
  for (const x of k.filter((y) => V[y].kind === 'image')) assert.ok(V[x].style && V[x].style.length > 20, x);
  for (const x of k) for (const c of ['report', 'magazine', 'stage', 'tile']) assert.ok(c in V[x].fit, `${x}.${c}`);
});

test('svg: 코드 소재는 덱 색 클래스를 쓰고, 데이터 그래픽은 실제 값대로 점을 채운다', { skip }, () => {
  const d = ok('svg', 'data', '--value', '43/50');
  assert.equal((d.match(/<circle /g) || []).length, 50);
  assert.match(d, /preserveAspectRatio="xMidYMid meet"/, '데이터 그래픽은 잘리지 않게(점 개수가 값)');
  assert.match(css, /\.vs>span\{position:absolute/, '설명 글은 모든 코드 소재에서 그림 안에 보인다');
  assert.ok(!/:has\(>\.vs-art\)>[^{]*\{[^}]*position:/.test(css), '표지 그림이 다른 자식(언어 표지·편집 상자)의 자리 잡기를 바꾸지 않는다');
  assert.equal((d.match(/class="k1"/g) || []).length + (d.match(/class="k2"/g) || []).length, 43);
  for (const kind of ['geo', 'plane', 'data']) {
    const m = ok('svg', kind, '--seed', '3', '--value', '21.4%');
    for (const c of new Set([...m.matchAll(/class="([^"]+)"/g)].flatMap((x) => x[1].split(' ')))) assert.ok(css.includes('.' + c), `${kind}: .${c}`);
  }
  assert.match(ok('svg', 'type', '--text', '21.4%'), /<b data-t="21\.4">21\.4<small>%<\/small><\/b>/);
  assert.notEqual(run('svg', 'type').status, 0, '타이포는 값이 없으면 지어내지 않는다');
  assert.notEqual(run('svg', 'data').status, 0, '데이터 그래픽은 값이 없으면 지어내지 않는다');
});

test('prompt: 자리·화풍·색 비중·글자 없음·금지 항목이 들어가고, 코드 소재는 거절한다', { skip }, () => {
  const p = ok('prompt', 'iso', '--subject', '데이터 선으로 이어진 프레스 설비 세 대', '--place', 'cover');
  for (const w of ['오른쪽 3분의 1', V.iso.style, '70%', '비율 16:9', '글자와 숫자 없이', '로고', 'embed vs-iso-cover.png']) assert.ok(p.includes(w), w);
  assert.match(ok('prompt', 'photo', '--subject', '작업자의 손'), /얼굴이 알아보이지 않게[\s\S]*--cap "생성 이미지"/);
  assert.match(ok('prompt', 'char2d', '--subject', '안전모 쓴 캐릭터'), /같은 캐릭터/);
  assert.notEqual(run('prompt', 'geo', '--subject', 'x').status, 0);
});

test('embed는 data URI 조각을 만들고, gallery는 10종 미리보기로 조립된다', { skip }, () => {
  const png = join(dir, 'a.png');
  const mk = 'import struct,zlib,sys\nw,h=40,30\nraw=b"".join(b"\\x00"+bytes([0,91,172])*w for _ in range(h))\nc=lambda t,d:struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)\nopen(sys.argv[1],"wb").write(b"\\x89PNG\\r\\n\\x1a\\n"+c(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+c(b"IDAT",zlib.compress(raw))+c(b"IEND",b""))';
  assert.equal(spawnSync(PY, ['-c', mk, png]).status, 0);
  const o = join(dir, 'a.html'); ok('embed', png, '--place', 'media', '--cap', '생성 이미지', '-o', o);
  assert.match(readFileSync(o, 'utf8'), /^<img src="data:image\/(png|jpeg);base64,[^"]+" alt=""><span class="vs-cap">생성 이미지<\/span>$/);
  const oc = join(dir, 'c.html'); ok('embed', png, '--place', 'cover', '--cap', '생성 이미지', '-o', oc);
  assert.match(readFileSync(oc, 'utf8'), /has-art style="--art:url\(data:image[^)]+\)"\n<span class="vs-cap">생성 이미지<\/span>/, '표지에도 생성 이미지 표시');
  const g = join(dir, 'v.html'); ok('gallery', '-o', g);
  const h = readFileSync(g, 'utf8');
  assert.equal((h.match(/<section class="variant"/g) || []).length, 10);
  assert.ok(h.includes('class="vs-art"') && h.includes('.vs-type>b'), '코드 소재와 visuals.css가 붙는다');
});

test('deck_pick: 안마다 비주얼 소재가 다르고 적어도 하나는 코드 소재, 캐릭터 2D·3D는 함께 두지 않는다', { skip }, () => {
  for (let s = 1; s <= 20; s++) {
    const r = spawnSync(PY, [join(SK, 'scripts', 'deck_pick.py'), '--json', '--no-memory', '--type', 'event', '--seed', String(s)], { encoding: 'utf8', env });
    const vs = JSON.parse(r.stdout).variants.map((v) => v.visual);
    assert.equal(new Set(vs).size, 3, 'seed ' + s);
    assert.ok(vs.some((v) => V[v].kind === 'code'), '코드 소재 seed ' + s);
    assert.ok(!(vs.includes('char2d') && vs.includes('char3d')), 'seed ' + s);
  }
});
