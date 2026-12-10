// ptp-deck: scripts/deck_pick.py(시안 조합 뽑기)가 자료에 맞추되 돌릴 때마다 다른 조합을 내고, 세 안을 서로 다르게 뽑는지 확인한다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const SCRIPT = join('skills', 'ptp-deck', 'scripts', 'deck_pick.py');
const PY = ['python3', 'python'].find((p) => spawnSync(p, ['--version']).status === 0);
const skip = PY ? false : 'python이 없어 건너뜀';
const dir = mkdtempSync(join(tmpdir(), 'deck-pick-'));
const pick = (...a) => {
  const r = spawnSync(PY, [SCRIPT, '--json', '--no-memory', ...a], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
  assert.equal(r.status, 0, r.stderr);
  return JSON.parse(r.stdout);
};
const BG = { 'lg-cine': 'dark', 'lg-bento': 'gray', 'lg-dash': 'gray' };

test('세 안은 언어가 다르고 바탕이 두 갈래 이상, 색 계열·포인트가 겹치지 않는다', { skip }, () => {
  for (let s = 1; s <= 25; s++) {
    const r = pick('--type', 'event', '--audience', 'public', '--seed', String(s));
    const L = r.variants.map((v) => v.lang);
    assert.equal(new Set(L).size, 3, 'seed ' + s);
    assert.ok(new Set(L.map((l) => BG[l] || 'light')).size >= 2, '바탕 seed ' + s);
    assert.ok(!(L.includes('lg-edit') && L.includes('lg-swiss')), '같은 배치 갈래 seed ' + s);
    const colors = r.variants.map((v) => v.color);
    assert.equal(new Set(colors).size, 3, '색 seed ' + s);
  }
});

test('같은 자료라도 뽑을 때마다 조합이 달라지고, 유형에 맞는 언어가 더 자주 나온다', { skip }, () => {
  const A = [], combos = new Set();
  for (let s = 1; s <= 40; s++) {
    const r = pick('--type', 'report', '--audience', 'staff', '--seed', String(s));
    A.push(r.variants[0].lang); combos.add(r.variants.map((v) => v.lang + v.color).join());
  }
  assert.ok(new Set(A).size >= 3, 'A안 언어가 한두 개에 고정되지 않는다: ' + [...new Set(A)]);
  assert.ok(combos.size >= 30, '조합이 다양하다: ' + combos.size);
  const dash = A.filter((x) => x === 'lg-dash').length;
  assert.ok(dash >= 8, '성과 보고면 대시보드가 자주 나온다: ' + dash);
});

test('자료를 읽어 유형을 추정하고, 사용자가 정한 항목은 모든 안에 고정한다', { skip }, () => {
  const p = join(dir, '자료.md');
  writeFileSync(p, '# 2027 참여기업 모집 공고\n- 신청 기간 2. 1.~2. 12.\n- 모집 30개사, 기업당 5,000만 원\n- 설명회 1. 22.\n1단계 진단 → 2단계 도입 → 3단계 확산\n');
  const r = pick('--from', p, '--fix', 'ratio=16:9', '--fix', 'color=보라', '--fix', 'density=2', '--seed', '3');
  assert.equal(r.type, 'event');
  for (const v of r.variants) {
    assert.equal(v.ratio, '16:9'); assert.equal(v.density, 2); assert.match(v.color, /^보라/);
    assert.match(v.attrs, /--sw:338mm;--sh:190mm;--blue:#5B3FA0/);
  }
});

test('--styles는 성격과 색 계열이 서로 다른 getdesign 스타일을 뽑는다', { skip }, () => {
  const seen = new Set();
  for (let s = 1; s <= 12; s++) {
    const r = pick('--type', 'pitch', '--styles', '--seed', String(s));
    const moods = r.variants.map((v) => v.mood);
    assert.equal(new Set(moods).size, 3, '성격 seed ' + s);
    r.variants.forEach((v) => { seen.add(v.style); assert.match(v.cmd, /deck_style\.py variant /); });
  }
  assert.ok(seen.size >= 20, '여러 스타일이 고루 나온다: ' + seen.size);
});

test('청중은 보고 대상 줄에서 먼저 찾고(본문의 "기업"에 끌리지 않음), --styles도 타이포 고정을 따른다', { skip }, () => {
  const p = join(dir, '성과.md');
  writeFileSync(p, '# 2026 성과보고\n- 보고: 성과보고회, 원장·시 산업정책과 대상\n- 참여기업 43개사, 기업당 1억 원, 기업 만족도 4.5점\n- 기업 생산성 21.4% 향상, 기업 불량률 27% 감소\n');
  const r = pick('--from', p, '--styles', '--fix', 'type=bold', '--seed', '5');
  assert.equal(r.audience, 'exec');
  for (const v of r.variants) assert.equal(v.data_type, 'bold');
});

test('세로형: ratio=a4p·9:16이면 크기가 세로이고 data-orient="portrait"가 붙는다', { skip }, () => {
  const a = pick('--type', 'report', '--seed', '4', '--fix', 'ratio=a4p');
  for (const v of a.variants) {
    assert.equal(v.ratio, 'A4 세로'); assert.equal(v.orient, 'portrait');
    assert.match(v.attrs, /data-orient="portrait"/); assert.match(v.attrs, /--sw:210mm;--sh:297mm/);
  }
  const b = pick('--type', 'report', '--seed', '4', '--fix', 'ratio=9:16', '--styles');
  for (const v of b.variants) { assert.equal(v.orient, 'portrait'); assert.equal(v.size, '--sw:190mm;--sh:338mm'); }
  const c = pick('--type', 'report', '--seed', '4');
  assert.ok(c.variants.every((v) => v.orient === 'landscape' && !/data-orient/.test(v.attrs)));
});

test('컨셉 4종: 세 안은 컨셉이 서로 다르고(여정형은 빠짐), 안마다 그 컨셉의 뼈대·배치를 알려 준다', { skip }, () => {
  const C = JSON.parse(readFileSync(join('skills', 'ptp-deck', 'assets', 'concepts.json'), 'utf8')).concepts;
  for (let s = 1; s <= 20; s++) {
    const r = pick('--type', 'pitch', '--seed', String(s));
    const K = r.variants.map((v) => v.concept);
    assert.equal(new Set(K).size, 3, 'seed ' + s);
    for (const v of r.variants) {
      assert.ok(C[v.concept], v.concept); assert.ok(v.lang in C[v.concept].langs, v.lang);
      assert.notEqual(v.lang, 'lg-journey'); assert.ok(v.layouts.length >= 3);
    }
  }
  const t = pick('--type', 'report', '--fix', 'concept=무대형', '--seed', '2');
  assert.equal(t.variants[0].concept, 'stage'); assert.equal(t.variants[0].lang, 'lg-cine');
  const p = pick('--fix', 'concept=stage', '--fix', 'ratio=9:16', '--seed', '2').variants[0];
  assert.equal(p.orient, 'portrait');
  for (const x of ['venn', 'cycle', 'hub', 'gantt']) assert.ok(!p.layouts.includes(x), '세로형에는 가로 전용 배치를 권하지 않는다: ' + x);
  assert.equal(pick('--type', 'report', '--fix', 'lang=lg-journey', '--seed', '2').variants[0].lang, 'lg-journey', '이름으로 고르면 여정형도 쓴다');
});
