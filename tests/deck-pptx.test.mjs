// ptp-deck: scripts/deck_pptx.py(완성 HTML → PPTX)가 글을 고칠 수 있는 텍스트 상자로, 그림·노트·전환을 제자리에 옮기는지 확인한다.
// 브라우저 자동화(python playwright)가 없는 환경에서는 건너뛴다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { unzipSync, strFromU8 } from 'fflate';

const SK = 'skills/ptp-deck';
const env = { ...process.env, PYTHONIOENCODING: 'utf-8' };
const PY = ['python3', 'python'].find((p) => spawnSync(p, ['-c', 'import playwright'], { env }).status === 0);
const dir = mkdtempSync(join(tmpdir(), 'deck-pptx-'));

const css = readFileSync(join(SK, 'assets/deck.css'), 'utf8');
const page = (n, body, attr = '') => `<div class="sheet-wrap"><section class="sheet" id="p${n}"${attr}><header class="page-head"><span class="sec">01</span></header>${body}<footer><span>기관 · 자료</span><span>0${n} / 02</span></footer></section><aside class="notes"><p>${n}쪽 대본 첫 줄</p><p>둘째 줄</p></aside></div>`;
const html = `<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>${css}</style></head><body><div id="deck" data-transition="fade">
${page(1, '<h2>지원 기업 매출이<br>두 배로 증가</h2><main><div class="cn-pills"><span><b style="margin-right:14px">묶음</b>ptp-pr</span></div><p style="color:#B85A06;font-weight:700">강조 문장</p><div style="opacity:.5"><p>흐린 글</p></div><span style="display:inline-block;transform:rotate(-90deg)">세로축</span><span style="display:inline-block;transform:perspective(400px) rotateX(20deg)">기울인판</span><span style="display:block;width:60px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis">아주아주긴제목이잘림</span><b style="color:color-mix(in srgb,#005BAC 80%,black)">섞은색</b><aside class="kpi"><b>87%</b></aside><pre style="font:14px monospace">if (a) {\n    run();    // 네 칸\n}</pre><div style="position:relative"><p>가려진글</p><div style="position:absolute;inset:0;background:#fff"></div></div><p>첫째 줄<br><br>셋째 줄 😀 𠀀</p></main>')}
${page(2, '<h2>그림 한 장</h2><main><svg width="300" height="200" viewBox="0 0 300 200"><rect width="300" height="200" fill="#005BAC"/><circle cx="150" cy="100" r="60" fill="#F5821E"/></svg></main>', ' data-transition="zoom"')}
</div></body></html>`;

test('deck_pptx: 쪽마다 슬라이드 하나, 글은 텍스트 상자(줄바꿈·여백 빈칸·색·굵기), 그림·노트·전환을 옮긴다', { skip: PY ? false : 'python playwright 없음' }, () => {
  const src = join(dir, 'd.html'); writeFileSync(src, html);
  const out = join(dir, 'd.pptx');
  const r = spawnSync(PY, [join(SK, 'scripts/deck_pptx.py'), src, '-o', out, '--scale', '1', '--json'], { env, encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const info = JSON.parse(r.stdout.trim().split('\n').pop());
  assert.equal(info.slides, 2); assert.equal(info.pics, 1); assert.equal(info.notes, 2);
  const z = unzipSync(readFileSync(out)); const f = (p) => strFromU8(z[p]);
  for (const p of Object.keys(z).filter((p) => /\.(xml|rels)$/.test(p))) {  // 모든 XML 조각이 바르게 닫힌다
    const chk = spawnSync(PY, ['-c', 'import sys,xml.dom.minidom as m;m.parseString(sys.stdin.buffer.read())'], { input: z[p] });
    assert.equal(chk.status, 0, p + ' XML 오류');
  }
  const s1 = f('ppt/slides/slide1.xml'), s2 = f('ppt/slides/slide2.xml');
  assert.match(f('ppt/presentation.xml'), /<p:sldIdLst><p:sldId id="256" r:id="rId10"\/><p:sldId id="257" r:id="rId11"\/><\/p:sldIdLst>/);
  const h2 = s1.match(/<p:txBody>(?:(?!<\/p:txBody>).)*지원 기업 매출이(?:(?!<\/p:txBody>).)*<\/p:txBody>/s)[0];
  assert.equal((h2.match(/<a:p>/g) || []).length, 2, '<br> 두 줄 → 문단 두 개(화면 줄바꿈 그대로)');
  assert.match(h2, /두 배로 증가/); assert.match(h2, /b="1"/);
  assert.match(s1, /<a:t>묶음 {2,}<\/a:t>|<a:t>묶음 {2,}ptp-pr<\/a:t>/, 'margin으로 띄운 자리는 빈칸으로');
  assert.match(s1, /srgbClr val="B85A06"/, '글자 색 그대로');
  assert.match(s1, /<p:bg><p:bgPr><a:blipFill/, '바탕은 슬라이드 배경 그림');
  assert.match(s1, /<p:transition spd="med"><p:fade\/><\/p:transition>/, '덱 기본 전환');
  assert.match(s2, /<p:transition spd="med"><p:zoom\/><\/p:transition>/, '쪽 전환이 덱보다 우선');
  assert.match(s2, /<p:pic>.*r:embed="rId3"/s, 'svg는 따로 옮길 수 있는 그림');
  assert.ok(Object.keys(z).some((p) => /^ppt\/media\/s2-p1\.png$/.test(p)));
  assert.match(f('ppt/notesSlides/notesSlide1.xml'), /1쪽 대본 첫 줄<\/a:t>.*둘째 줄/s, '발표 대본 → 슬라이드 노트');
  assert.ok(!/지원 기업 매출이/.test(f('ppt/slides/slide2.xml')), '다른 쪽 글이 섞이지 않는다');
  assert.match(s1, /<a:alpha val="50000"\/><\/a:srgbClr>(?:(?!<\/a:r>).)*흐린 글/s, '조상의 opacity는 글자 투명도로');
  const pre = s1.match(/<p:txBody>(?:(?!<\/p:txBody>).)*<a:t>if \(a\) \{<\/a:t>(?:(?!<\/p:txBody>).)*<\/p:txBody>/s)[0];
  const ps = pre.split('<a:p>').slice(1);
  assert.ok(!/marL/.test(ps[0]) && /marL="\d+"/.test(ps[1]) && !/marL/.test(ps[2]), '들여 쓴 줄은 제자리(marL)');
  assert.match(pre, /<a:t>run\(\); {4}\/\/ 네 칸<\/a:t>/, '코드 글은 빈칸 수 그대로');
  assert.match(pre, /typeface="Consolas"/, '고정폭 글꼴은 Consolas');
  assert.ok(!/세로축|아주아주/.test(s1), '돌린 글·잘린 글은 바탕에 남긴다');
  assert.match(s1, /기울인판/, '앞뒤로 기울인(3D) 글은 옮긴다');
  assert.match(s1, /srgbClr val="00498A">(?:(?!<\/a:r>).)*섞은색/s, 'color-mix(color(srgb …))도 제 색');
  assert.ok(!/가려진글/.test(s1), '뒤에 오는 면에 가린 글은 바탕에');
  assert.match(s1, /<a:t>87%<\/a:t>/, '노트가 아닌 aside 글은 텍스트 상자');
  const gap = s1.match(/<p:txBody>(?:(?!<\/p:txBody>).)*첫째 줄(?:(?!<\/p:txBody>).)*<\/p:txBody>/s)[0];
  assert.match(gap, /<a:spcBef><a:spcPts val="[1-9]\d*"\/><\/a:spcBef>(?:(?!<\/a:p>).)*셋째 줄 😀 𠀀/s, '빈 줄 자리는 문단 앞 간격, 이모지·확장 한자는 한 글자');
  const r2 = spawnSync(PY, [join(SK, 'scripts/deck_pptx.py'), src, '-o', join(dir, 'n.pptx'), '--scale', '1', '--json', '--no-notes'], { env, encoding: 'utf8' });
  assert.equal(r2.status, 0, r2.stderr);
  assert.equal(JSON.parse(r2.stdout.trim().split('\n').pop()).notes, 0);
  assert.ok(!Object.keys(unzipSync(readFileSync(join(dir, 'n.pptx')))).some((p) => /notesSlide\d/.test(p)), '--no-notes면 노트를 넣지 않는다');
});
