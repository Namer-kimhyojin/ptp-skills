// ptp-deck: scripts/deck_qa.py(품질 검수)가 일부러 넣은 문제를 찾고, 멀쩡한 쪽은 문제 삼지 않는지 확인한다.
// 브라우저 자동화(python playwright)가 없는 환경에서는 건너뛴다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const SK = 'skills/ptp-deck';
const env = { ...process.env, PYTHONIOENCODING: 'utf-8' };
const PY = ['python3', 'python'].find((p) => spawnSync(p, ['-c', 'import playwright'], { env }).status === 0);
const dir = mkdtempSync(join(tmpdir(), 'deck-qa-'));

const page = (n, h2, main, cls = '') => `<div class="sheet-wrap"><section class="sheet ${cls}"><header class="page-head"><span class="sec">01</span></header><h2>${h2}</h2><main>${main}</main><footer><span>기관 · 자료</span><span>0${n} / 04</span></footer></section></div>`;
const PAGES = [
  page(1, '지원 기업 매출이 1년 만에 두 배로 증가', '<div class="two-cols"><div class="card"><h3>매출</h3><p>기업당 평균 4.2억 원</p></div><div class="card"><h3>고용</h3><p>기업당 평균 3.1명 증가</p></div></div>'),
  page(2, '성과', '<p style="color:#c8d0da">바탕과 거의 같은 색의 글자</p><p style="font-size:8px">아주 작은 글자</p><p style="width:12.5em;font-size:20px;letter-spacing:0;font-family:monospace">가나다라마바사아자차카타 파</p>'),
  page(3, '혁신적인 시너지 극대화를 통한 지역 경쟁력의 획기적 도약!', '<ul><li>참여 기업이 늘었습니다.</li><li>🚀 성장 가속</li></ul>'),
  page(4, '넘치는 쪽', '<div style="height:900mm">긴 내용</div>'),
];

test('deck_qa: 넘침·작은 글자·낮은 대비·한 글자 줄·상투어·개조식·주제어 제목을 찾는다', { skip: PY ? false : 'python playwright 없음' }, () => {
  const p = join(dir, 'qa.html');
  writeFileSync(p, `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>t</title><style>/*DECK_CSS*/</style></head><body><div id="deck" data-density="2">${PAGES.join('')}</div><script>/*DECK_JS*/</script></body></html>`);
  assert.equal(spawnSync(PY, [join(SK, 'scripts', 'deck_build.py'), 'build', p], { env }).status, 0);
  const r = spawnSync(PY, [join(SK, 'scripts', 'deck_qa.py'), p, '--json', '--out', join(dir, 'out')], { encoding: 'utf8', env, timeout: 180000 });
  assert.equal(r.status, 1, '고칠 것이 있으면 끝 상태 1: ' + r.stderr);
  const res = JSON.parse(r.stdout);
  const has = (lv, page, kind, re) => res[lv].some((x) => x.page === page && x.kind === kind && (!re || re.test(x.msg)));
  assert.ok(has('must', 4, '넘침'), '4쪽 넘침');
  assert.ok(has('must', 2, '글자 크기'), '2쪽 작은 글자');
  assert.ok(has('must', 2, '대비'), '2쪽 낮은 대비');
  assert.ok(has('look', 2, '제목', /주제어/), '2쪽 주제어 제목');
  assert.ok(has('look', 2, '줄바꿈', /한 글자/), '2쪽 한 글자 줄');
  assert.ok(has('look', 3, '문장', /개조식/) && has('look', 3, '문장', /이모지/) && has('look', 3, '문장', /느낌표/), '3쪽 문장 규칙');
  assert.ok(res.look.some((x) => x.kind === '상투어' && /시너지/.test(x.msg)), '상투어');
  assert.ok(!res.must.some((x) => x.page === 1) && !res.look.some((x) => x.page === 1 && x.kind !== '채움'), '멀쩡한 1쪽은 문제 없음: ' + JSON.stringify(res.must.concat(res.look).filter((x) => x.page === 1)));
  assert.deepEqual(res.story.map((x) => x.page), [1, 2, 3, 4], '스토리라인은 모든 쪽');
});

test('deck_qa: 디자인 시안 파일(.variant)의 쪽도 검사한다 — 0쪽으로 통과하지 않는다', { skip: PY ? false : 'python playwright 없음' }, () => {
  const p = join(dir, 'mock.html');
  writeFileSync(p, `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>t</title><style>/*DECK_CSS*/
/*CMP_CSS*/</style></head><body class="compare"><section class="variant" data-density="2" style="--blue:#0f5132"><div class="variant-sheets">${PAGES[0]}${PAGES[3]}</div></section><script>/*CMP_JS*/</script></body></html>`);
  assert.equal(spawnSync(PY, [join(SK, 'scripts', 'deck_build.py'), 'build', p], { env }).status, 0);
  const r = spawnSync(PY, [join(SK, 'scripts', 'deck_qa.py'), p, '--json', '--out', join(dir, 'out-m')], { encoding: 'utf8', env, timeout: 180000 });
  const res = JSON.parse(r.stdout);
  assert.deepEqual(res.story.map((x) => x.page), [1, 2], '시안의 쪽 2개');
  assert.ok(res.must.some((x) => x.page === 2 && x.kind === '넘침'), '시안 2쪽 넘침');
});

test('deck_style: 강조색이 주색 면에서 안 보이는 스타일은 --accent-on을 4.5:1로 맞춘다', { skip: PY ? false : 'python 없음' }, () => {
  const r = spawnSync(PY, ['-c', `import sys;sys.path.insert(0,'${join(SK, 'scripts').replace(/\\/g, '/')}');import deck_style as d
for n in ('notion','apple','nvidia','uber'):
    t=d.find(n);v=t['vars'];a=d.accent_on(v);assert a and d.cr(a,v['blue'])>=4.5,(n,a);assert '--accent-on:' in d.decl(t)
assert d.accent_on({'blue':'#005bac','accent':'#ffd166'}) is None
print('ok')`], { encoding: 'utf8', env });
  assert.equal(r.stdout.trim(), 'ok', r.stderr);
  const css = readFileSync(join(SK, 'assets', 'extras', 'languages.css'), 'utf8');
  assert.ok(css.includes('.bn .dark .lb{color:var(--accent-on,var(--accent))}') && css.includes('.bn .dark :is(h1,h2,h3) em{color:var(--accent-on,var(--accent))}'));
});

test('deck_qa: 스위스 큰 숫자 쪽은 넘침이 아니고, 전체 한 장 그림은 덱의 밀도를 그대로 쓴다', { skip: PY ? false : 'python playwright 없음' }, () => {
  const p = join(dir, 'swiss.html');
  const sheet = `<div class="sheet-wrap"><section class="sheet lg-swiss"><header><div class="section-lockup"><b class="section-number">01</b><span class="section-name">성과</span></div></header><div class="sw-rule"></div><h2>생산성 <em>21.4%</em> 증가</h2><main><div class="sw-hero"><span class="sw-num">21.4%</span><div class="sw-cols" style="--n:1"><div class="sw-col"><b>불량률</b><strong>2.6% → 1.9%</strong></div></div></div></main><footer><span>기관 · 자료</span><span>01 / 01</span></footer></section></div>`;
  writeFileSync(p, `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>t</title><style>/*DECK_CSS*/</style></head><body><div id="deck" data-density="1">${sheet}</div><script>/*DECK_JS*/</script></body></html>`);
  assert.equal(spawnSync(PY, [join(SK, 'scripts', 'deck_build.py'), 'build', p], { env }).status, 0);
  const r = spawnSync(PY, [join(SK, 'scripts', 'deck_qa.py'), p, '--json', '--out', join(dir, 'out-sw')], { encoding: 'utf8', env, timeout: 180000 });
  const res = JSON.parse(r.stdout);
  assert.ok(!res.must.some((x) => x.kind === '넘침'), JSON.stringify(res.must));
  assert.match(readFileSync(join(SK, 'scripts', 'deck_qa.py'), 'utf8'), /c\.dataset\.density=dk\.dataset\.density/);
});

test('deck_qa: 같은 배치가 세 쪽 이어지거나 본문 8쪽 이상에 배치가 5가지 미만이면 알린다', { skip: PY ? false : 'python playwright 없음' }, () => {
  const p = join(dir, 'variety.html');
  const same = (n) => page(n, '결론 문장 ' + n + '번 쪽 내용 요약', '<div class="two-cols"><div class="card"><h3>가</h3><p>내용</p></div><div class="card"><h3>나</h3><p>내용</p></div></div>');
  const other = (n) => page(n, '결론 문장 ' + n + '번 쪽 내용 요약', '<div class="intro"><b>요약</b><p>내용</p></div>');
  const pages = [same(1), same(2), same(3), same(4), other(5), same(6), other(7), same(8)];
  writeFileSync(p, `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>t</title><style>/*DECK_CSS*/</style></head><body><div id="deck" data-density="2">${pages.join('')}</div><script>/*DECK_JS*/</script></body></html>`);
  assert.equal(spawnSync(PY, [join(SK, 'scripts', 'deck_build.py'), 'build', p], { env }).status, 0);
  const r = spawnSync(PY, [join(SK, 'scripts', 'deck_qa.py'), p, '--json', '--out', join(dir, 'out-var')], { encoding: 'utf8', env, timeout: 180000 });
  const res = JSON.parse(r.stdout);
  const run = res.look.filter((x) => x.kind === '배치' && x.page === 1);
  assert.equal(run.length, 1, JSON.stringify(res.look));
  assert.match(run[0].msg, /4쪽 이어짐/);
  assert.ok(res.look.some((x) => x.kind === '배치' && x.page == null && /2가지뿐/.test(x.msg)), '가짓수 경고');
});

test('언어 겉옷: 시네마틱 다크 쪽에 기본 지표 카드·표·상태를 그대로 써도 대비 문제가 없다', { skip: PY ? false : 'python playwright 없음' }, () => {
  const p = join(dir, 'cine.html');
  const main = '<div class="metrics"><div class="metric"><span>목표</span><strong>40<small>개사</small></strong><p>2026 계획</p></div><div class="metric primary"><span>완료</span><strong>41<small>개사</small></strong><p>11. 30. 기준</p></div></div><table><thead><tr><th>구분</th><th>상태</th></tr></thead><tbody><tr><td>구축</td><td><span class="status pending">진행중</span></td></tr><tr><td>측정</td><td><span class="status planned">추진 계획</span></td></tr></tbody></table><div class="note">기준일 2026. 11. 30.</div>';
  writeFileSync(p, `<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>t</title><style>/*DECK_CSS*/ /*LANG_CSS*/</style></head><body><div id="deck" data-density="2">${page(1, '41개사 구축 완료, 목표 넘어', main, 'lg-cine')}</div><script>/*DECK_JS*/</script></body></html>`);
  assert.equal(spawnSync(PY, [join(SK, 'scripts', 'deck_build.py'), 'build', p], { env }).status, 0);
  const r = spawnSync(PY, [join(SK, 'scripts', 'deck_qa.py'), p, '--json', '--out', join(dir, 'out-cine')], { encoding: 'utf8', env, timeout: 180000 });
  const res = JSON.parse(r.stdout);
  assert.ok(!res.must.some((x) => x.kind === '대비'), JSON.stringify(res.must));
  const css = readFileSync(join(SK, 'assets', 'extras', 'languages.css'), 'utf8');
  assert.ok(css.includes('8. 언어 겉옷'), '겉옷 절');
  for (const lg of ['policy', 'edit', 'cine', 'bento', 'dash', 'swiss', 'journey']) assert.ok(css.includes(`.lg-${lg} :is(.metric,`), lg + ' 카드 겉옷');
  assert.ok(css.includes('.lg-cine main:has(>[class*="cn-"])'), '언어 본문 배치는 언어 부품이 있을 때만');
});
