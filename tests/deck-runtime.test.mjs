// ptp-deck: assets/deck.css·deck.js가 SKILL.md의 CSS·JS 블록과 같은지 확인한다.
// 스킬은 코드 실행이 되면 이 파일을 넣고, 안 되면 SKILL.md 블록을 옮겨 적으므로 둘이 어긋나면 안 된다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';

const dir = new URL('../skills/ptp-deck/', import.meta.url);
const read = (p) => readFileSync(new URL(p, dir), 'utf8').replace(/\r\n/g, '\n');
const skill = read('SKILL.md');

function block(head, lang) {
  const i = skill.indexOf(head);
  assert.ok(i >= 0, `SKILL.md에 "${head}" 제목이 있어야 합니다`);
  const a = skill.indexOf('\n', skill.indexOf('```' + lang, i)) + 1;
  return skill.slice(a, skill.indexOf('```', a));
}

test('assets/deck.css가 SKILL.md의 CSS 블록과 같다', () => {
  assert.equal(read('assets/deck.css'), block('### CSS (', 'css'));
});

test('assets/deck.js가 SKILL.md의 JS 블록과 같다', () => {
  assert.equal(read('assets/deck.js'), block('### JS (', 'js'));
});

test('덱 틀에 CSS·JS 자리표시가 있다', () => {
  assert.ok(skill.includes('<style>/*DECK_CSS*/</style>'));
  assert.ok(skill.includes('<script>/*DECK_JS*/</script>'));
});

test('발표 배율은 숨겨질 수 있는 쪽이 아니라 측정 상자(pageSize)로 잰다', () => {
  // 발표 중에는 지금 쪽 말고는 display:none이라 크기가 0으로 재진다. 첫 쪽을 재면 2쪽 이후에서 전체 화면 배율이 깨진다.
  const js = read('assets/deck.js');
  assert.ok(js.includes('function pageSize()'), 'pageSize 함수가 있어야 합니다');
  assert.ok(!/wraps\[0\]\.firstElementChild\s*,\s*W\s*=/.test(js), 'fit이 첫 쪽 크기로 배율을 재면 안 됩니다');
  assert.ok(js.includes('if(!isFinite(sc)||sc<=0)return;'), '잘못된 배율을 적용하지 않아야 합니다');
});

test('QR 도구(assets/vendor/qrcode.js)가 있고 SKILL.md의 CDN 무결성 값과 같은 파일이다', async () => {
  const { createHash } = await import('node:crypto');
  const buf = readFileSync(new URL('assets/vendor/qrcode.js', dir));
  const sri = 'sha384-' + createHash('sha384').update(buf).digest('base64');
  assert.ok(skill.includes('qrcode-generator@2.0.4/dist/qrcode.js" integrity="' + sri + '"'), 'SKILL.md의 qrcode-generator 무결성 값이 파일과 달라요');
  assert.ok(buf.toString('utf8').includes('MIT license'), 'MIT 라이선스 머리말을 지우지 않아야 합니다');
  assert.ok(skill.includes('| `class="qr"` | QR 도구'), '조립 안내(deck_build.py)가 QR 도구를 덱에 넣는다고 적어야 합니다');
});

test('ECharts는 불러오기 전에 대체 표로 굳지 않고, 숨은 쪽은 보일 때 그린다', () => {
  const js = read('assets/deck.js');
  assert.ok(js.includes("if(!window.echarts){if(document.readyState==='complete')ecFallback("), '도구를 불러오기 전(로드 전)에는 대체 표를 넣지 않아야 합니다');
  assert.ok(js.includes('new ResizeObserver'), '크기가 생길 때 그리도록 ResizeObserver를 써야 합니다');
  assert.ok(js.includes("renderer:'svg'"), '인쇄가 선명하도록 SVG로 그려야 합니다');
  assert.ok(js.includes("typeof ecReplay==='function'&&ecReplay(w)"), '쪽이 나타날 때 다시 재생해야 합니다');
  assert.ok(/echarts@6\.1\.0\/dist\/echarts\.min\.js" integrity="sha384-[A-Za-z0-9+/=]+"/.test(skill), 'ECharts 불러오기 태그에 무결성 값이 있어야 합니다');
});

test('Chart.js 차트는 화면 배율과 상관없이 쪽 안 크기로 그리고, 연한 막대 안 값은 진한 글자로 쓴다', () => {
  // 인자 없는 resize()는 Chart.js가 getBoundingClientRect(확대·축소된 크기)로 재므로 그냥 볼 때와 전체 화면이 달라진다.
  const js = read('assets/deck.js'), css = read('assets/deck.css');
  assert.ok(js.includes('ch.resize=(w,h)=>rz(w===undefined&&f.clientWidth?f.clientWidth:w'), 'resize를 쪽 안 크기(clientWidth)로 고정해야 합니다');
  assert.ok(!/f\._ch\.resize\(\);if\(!RMc/.test(js.replace('if(f.clientWidth&&f.clientHeight)f._ch.resize();', '')), '고정하지 않은 resize()를 부르면 안 됩니다');
  assert.ok(js.includes('function cjsDark('), '막대 색에 따라 안쪽 글자 색을 골라야 합니다');
  assert.ok(css.includes('.split>*,.two-cols>*,.three-cols>*{min-width:0}'), '차트가 커져도 칸이 밀려나지 않아야 합니다');
});

test('밀도 단계는 분량을 막지 않고 글자 크기를 함께 바꾼다(4단계, 배율 --k)', () => {
  const css = read('assets/deck.css'), js = read('assets/deck.js');
  assert.ok(!/font-size:(?!max\()[\d.]+pt/.test(css.replace(/font-size:(?:[0-8](?:\.\d+)?|9)pt/g, '')), '9pt 넘는 글자 크기는 모두 밀도 배율(--k)을 곱해야 합니다');
  for (const [lv, k] of [['1', '1.15'], ['3', '.88'], ['4', '.78']]) assert.ok(css.includes(`.sheet[data-density="${lv}"]`) && css.includes(`{--k:${k}}`), `${lv}단계 배율 ${k}`);
  assert.ok(css.includes('.sheet>header,.sheet>footer,.dens{--k:1}'), '머리글·바닥글은 단계와 상관없이 같은 크기');
  assert.ok(js.includes("4:['밀집',600,6,12,78]"), '편집 배지에 4단계가 있어야 합니다');
  assert.ok(js.includes('over=m.scrollHeight>m.clientHeight+1'), '배지는 실제로 넘칠 때만 경고해야 합니다');
  assert.ok(!skill.includes('발표형 덱에서 3단계는 안 된다'), '단계를 막는 규칙이 남아 있으면 안 됩니다');
});

test('표지 장면은 정해진 네 가지이고, 장면마다 움직이는 요소는 하나다', () => {
  const js = read('assets/deck.js'), css = read('assets/deck.css');
  const i = js.indexOf('function sceneSVG('), body = js.slice(i, js.indexOf('function sceneInit(', i));
  assert.ok(i > 0, 'sceneSVG가 있어야 합니다');
  for (const t of ['sea', 'rise', 'geo', 'lines']) {
    const seg = body.slice(body.indexOf(`if(t==='${t}')`)).split("if(t==='")[1];
    const moving = new Set((seg.match(/sc-(wave2?|glow|spin|pulse|drift)/g) || []).map(m => m.replace('wave2', 'wave')));
    assert.equal(moving.size, 1, `${t} 장면의 움직임은 한 가지여야 합니다(물결은 두 줄): ${[...moving]}`);
  }
  assert.ok(js.includes(".replace(/sc(Sky|Sea|Fill|Line)/g,'$&'+(++sceneN))"), '쪽마다 그림 id가 달라야 숨은 쪽의 그라디언트를 잃지 않습니다');
  assert.ok(css.includes('@media print{.scene-bg *{animation:none!important}}'), '인쇄에서는 멈춰야 합니다');
  assert.ok(skill.includes('**기관명은 표지에 한 번만.**'), '표지 기관명 반복 규칙');
});

test('색 보기는 계열로 묶여 있고, 시안 세 안은 서로 다른 계열을 쓴다', () => {
  const rows = [...skill.matchAll(/^\| ([^|]+?) \| (파랑|초록|보라|무채) \| [^|]+ \| `(#[0-9A-Fa-f]{6})` \|/gm)];
  const fams = new Set(rows.map(r => r[2]));
  assert.ok(rows.length >= 7 && fams.size >= 4, '색 표에 계열(파랑·초록·보라·무채)이 있어야 합니다');
  const lum = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(x => x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
  for (const r of rows) assert.ok(1.05 / (lum(r[3]) + 0.05) >= 4.5, `${r[1]}(${r[3]})는 흰 바탕 대비 4.5:1 이상이어야 합니다`);
  assert.ok(skill.includes('**세 안은 서로 다르게 느껴져야 한다.**'), '시안 색 계열 규칙');
  assert.ok(!read('assets/deck.css').includes('#f2f7fc'), '표지 배경에 파란 기운을 고정하면 안 됩니다(--sky-soft 사용)');
});

test('보관용 배경 효과(물결선·궤도·연결망) 코드가 남아 있고 사용 조건이 적혀 있다', () => {
  const js = read('assets/extras/cover-motifs.js'), css = read('assets/extras/cover-motifs.css');
  for (const t of ["type==='wave'", "type==='orbit'", "type==='net'"]) assert.ok(js.includes(t), t);
  assert.ok(js.includes('IntersectionObserver') && js.includes('beforeprint'), '보일 때만 그리고 인쇄에서는 멈춰야 합니다');
  assert.ok(css.includes('canvas.motif'), 'CSS');
  assert.ok(skill.includes('배경 그림(장면 또는 사용자 사진)과 어울리는 배경 효과일 때만'), '사용 조건');
});

test('테마마다 포인트 색(--accent·--accent-ink)이 있고 글자용은 대비 4.5:1 이상이다', () => {
  const rows = [...skill.matchAll(/^\| ([^|]+?) \| (?:파랑|초록|보라|무채) \|.*\| [^|`]*`(#[0-9A-Fa-f]{6})` \/ `(#[0-9A-Fa-f]{6})` \|$/gm)];
  assert.ok(rows.length >= 7, '색 표의 모든 테마에 포인트 색이 있어야 합니다');
  const lum = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(x => x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
  for (const r of rows) assert.ok(1.05 / (lum(r[3]) + 0.05) >= 4.5, `${r[1]} 포인트 글자색 ${r[3]}`);
  const css = read('assets/deck.css');
  assert.ok(css.includes('--accent:#F5821E;--accent-ink:#B85A06'), '기본 포인트 색');
  assert.ok(css.includes('border-right:19px solid var(--accent)') && css.includes('.section-number{box-shadow:inset 0 -4px 0 var(--accent)}'), '포인트 색을 쓰는 자리');
});

test('자체 검수·진행 막대·간지 쪽 목록·선 물결 장면이 있다', () => {
  const js = read('assets/deck.js'), css = read('assets/deck.css');
  assert.ok(js.includes('window.deckCheck=deckCheck') && /\[\?&\]check\b/.test(js), '?check 자체 검수');
  assert.ok(js.includes("iss.push('쪽 밖: '") && js.includes("iss.push('본문 영역 밖: '"), '쪽 밖·본문 밖 개체 검사');
  assert.ok(js.includes("prog.id='prog'") && js.includes("crumb.id='crumb'"), '진행 막대와 현재 위치');
  assert.ok(js.includes('function divLists()') && js.includes(".agenda a,.div-list a"), '간지 쪽 목록과 이동');
  assert.ok(js.includes("s.matches('.divider')") && js.includes("?'zoom':dk"), '간지 확대 전환');
  assert.ok(js.includes("if(t==='lines')") && css.includes('.scene-bg .sc-drift'), '선 물결 장면');
  assert.ok(js.includes("#prog,#crumb,#ckp"), '저장본에서는 검수·막대를 뺀다');
  assert.ok(css.includes('@media print{#prog,#crumb,#ckp{display:none!important}'), '인쇄에서 숨김');
});

test('배경 루프(data-loop) 11종이 있고, 저장 때 빠지며, 보일 때만 돈다', () => {
  const js = read('assets/extras/bg-loop.js'), css = read('assets/extras/bg-loop.css'), mo = read('references/motion.md');
  assert.ok(!/<\/script/i.test(js), 'bg-loop.js에 </script가 있으면 HTML 안에서 스크립트가 끊깁니다');
  assert.doesNotThrow(() => new Function(js), 'bg-loop.js 문법');
  const names = ['constellation', 'starfield', 'waves', 'orbits', 'dust', 'grid', 'flow', 'ripple', 'aurora', 'rain', 'bokeh'];
  for (const n of names) { assert.ok(js.includes(` ${n}:{`), `효과 ${n}`); assert.ok(mo.includes(`\`${n}\``), `motion.md에 ${n}`); }
  assert.ok(js.includes('IntersectionObserver') && js.includes('beforeprint') && js.includes('prefers-reduced-motion'), '보일 때만 그리고 인쇄·움직임 줄이기에서는 멈춘 장면');
  assert.ok(js.includes("querySelectorAll('canvas.bg-loop')") && js.includes('p.prepend(n)'), '저장할 때 캔버스를 빼고 되돌린다');
  assert.ok(css.includes('z-index:-1') && css.includes('data-loop-side=right'), '글자 뒤 층, 글자 쪽 비우기');
  assert.ok(skill.includes('bg-loop.js') && skill.includes('examples/bg-loop-gallery.html'), 'SKILL.md 안내와 효과 모음');
  assert.ok(existsSync(new URL('examples/bg-loop-gallery.html', dir)), '효과 모음 파일');
});

test('저장할 때 이웃한 도구 버튼을 빼고 되돌려도 오류가 나지 않는다(역순 복원)', () => {
  assert.ok(read('assets/extras/presenter.js').includes('out.reverse().forEach'), '이웃한 버튼을 순서대로 되돌리면 insertBefore 오류로 저장이 멈춥니다');
});

test('레이저 포인터는 보기·발표 모두에서 켜지고 궤적은 부드럽게 사라진다', () => {
  const js = read('assets/deck.js'), css = read('assets/deck.css');
  assert.ok(js.includes("if(editing)t='none';") && !js.includes("t==='laser'&&!presenting"), '보기 화면에서도 레이저');
  assert.ok(css.includes('.toolbar #lz{display:inline-flex}') && css.includes('body.laser #laser{display:block}'), '툴바 버튼과 점이 보기 화면에도');
  assert.ok(js.includes('quadraticCurveTo') && js.includes('shadowBlur'), '꺾임 없이 곡선으로 잇고 번지듯 사라짐');
});

test('레이저 궤적 캔버스는 화면 크기로 표시된다(화면 배율 125%·150%에서도 마우스 위치에 그려짐)', () => {
  // trDraw는 캔버스를 innerWidth×devicePixelRatio 화소로 만든다. CSS 크기가 없으면 캔버스가 그 화소 수만큼 CSS px로 늘어나 궤적이 배율만큼 바깥에 그려진다.
  const css = read('assets/deck.css');
  const rule = css.match(/#trail\{[^}]*\}/)?.[0] || '';
  assert.ok(rule.includes('width:100vw') && rule.includes('height:100vh'), '#trail에 화면 크기 지정');
});

test('개체 효과와 쪽 전환은 따로 여는 창이다', () => {
  for (const id of ['id="fxbtn"', 'id="trbtn"', 'id="fxpop"', 'id="trpop"', '1번째 넘김', '모든 쪽에 적용']) assert.ok(skill.includes(id), id);
  assert.ok(!skill.includes('<select id="anim"') && !skill.includes('<select id="trans"'), '한 막대에 섞인 선택 상자는 없어야 합니다');
  const js = read('assets/deck.js');
  assert.ok(js.includes('function fxPop(') && js.includes('fxOpen()'), '한 번에 하나, Esc로 닫기');
});

test('기획·스크립트·발표자 도구 부품이 있고 인라인 스크립트를 끊지 않는다', () => {
  const pres = read('assets/extras/presenter.js'), story = read('assets/extras/story-kit.js'), scenes = read('assets/extras/scenes.css'), mk = read('assets/extras/motion-kit.css');
  for (const [n, js] of [['presenter.js', pres], ['story-kit.js', story], ['motion-kit.js', read('assets/extras/motion-kit.js')]]) {
    assert.ok(!/<\/script/i.test(js), `${n}에 </script가 있으면 HTML 안에서 스크립트가 끊깁니다`);
    assert.doesNotThrow(() => new Function(js), `${n} 문법`);
  }
  assert.ok(pres.includes('screen.isExtended===false') && pres.includes("openWin(auto){if(SINGLE())"), '화면이 하나면 발표자 도구를 열지 않는다');
  assert.ok(pres.includes('getScreenDetails') && !pres.includes('switchStage') && !pres.includes('stageBtn'), '여러 화면: 발표자 도구를 다른 화면에 두고, 발표 화면 바꾸기(D)는 없다');
  assert.ok(!pres.includes("id='ptp-script'") && !pres.includes('scriptBtn'), '발표 화면에는 스크립트 패널이 없다(스크립트는 발표자 도구에서만)');
  for (const id of ['id="ed"', 'id="sv"', 'pv-keys']) assert.ok(pres.includes(id), `발표자 도구: ${id}(스크립트 고치기·저장·단축키 묶음)`);
  assert.ok(!pres.includes('id="ps"') && !/function present\(/.test(pres), '발표자 도구: 시작·종료 버튼 없음(전체 화면은 덱 창에서만)');
  assert.ok(pres.includes('function breathe(') && pres.includes('--ptp-breath'), '숨 단위 줄바꿈');
  assert.ok(pres.includes("querySelectorAll('#notesBtn')"), '저장 때 발표자 도구 버튼 제외');
  assert.ok(story.includes('window.deckPlan=deckPlan') && /\[\?&\]plan\b/.test(story) && story.includes("--mo-tempo"), '?plan 점검과 빠르기');
  assert.ok(mk.includes('*var(--mo-tempo,1)'), '모션 길이에 빠르기 곱하기');
  assert.ok(mk.includes('[data-bg=drift]') && mk.includes('[data-bg=ken]') && /print\{[^}]*\[data-bg\]/.test(mk), '표지 배경 움직임(drift·ken)과 인쇄 때 멈춤');
  assert.ok(!/\.sc-loop \.ring,\.sc-loop \.orb\{[^}]*transform:/.test(scenes), '궤도 점은 transform 대신 translate로 가운데 맞춤(rotate와 섞이면 중심이 어긋남)');
  for (const c of ['.sc-vs', '.sc-route', '.sc-app', '.sc-term', '.sc-chat', '.sc-anno', '.sc-loop', '.sc-ver', '.sc-board', '.sc-evo', '.sc-todo', '.sc-ways', '.sc-num']) assert.ok(scenes.includes(c), c);
  for (const bad of ['.sc-app .side', '.sc-term .bar', '.ai.ask', '>div.next']) assert.ok(!scenes.includes(bad), `덱 CSS와 겹치는 이름 ${bad}`);
  for (const f of ['references/planning.md', 'references/presenter.md', 'references/scenes.md']) assert.ok(skill.includes(f), `SKILL.md가 ${f}를 가리켜야 합니다`);
  const ref = read('references/presenter.md');
  assert.ok(ref.includes('이름표') && ref.includes('교양 있는 구어체') && ref.includes('보조 모니터'), '스크립트 규칙·발표자 도구 안내');
});

test('목차·진행 막대는 디자인 언어의 표지·간지·섹션 표시도 읽고, 표시 없는 쪽을 도입·마무리로 나눈다', () => {
  const js = read('assets/deck.js');
  for (const k of ['.cn-cover', '.cn-div', '.cn-sec', '.cn-end', "'도입'"]) assert.ok(js.includes(k), `섹션 판별: ${k}`);
  assert.ok(js.includes('function sheetSec(') && /function progKey\(s\)\{const f=sheetSec\(s\)/.test(js), '목차와 진행 막대가 같은 판별을 쓴다');
  assert.ok(js.includes('function fitCrumb('), '경로 표시는 툴바 왼쪽 남은 폭에 맞춘다');
});

test('주 버튼은 마우스를 올려도 흐려지지 않고, 편집 막대는 한 줄로 저장이 맨 오른쪽에 온다', () => {
  const css = read('assets/deck.css');
  assert.ok(css.includes('.toolbar .primary:hover{background:var(--red)'), '툴바 발표 시작 hover는 빨강');
  assert.ok(css.includes('.edit-bar .primary:hover{background:var(--ui-acc)'), '편집 막대 저장 hover 배경');
  assert.ok(css.includes('.edit-bar{width:max-content;flex-wrap:nowrap}'), '편집 막대 한 줄');
});

test('코드·키 글씨는 한글 서체가 있는 고정폭 묶음을 써서 굴림체로 대체되지 않는다', () => {
  const css = read('assets/deck.css');
  assert.ok(/--font-mono:Consolas,[^;]*"Noto Sans KR"[^;]*,monospace;/.test(css), '--font-mono에 Noto Sans KR');
  assert.ok(css.includes('code,kbd,pre,samp{font-family:var(--font-mono)}'), 'code·kbd·pre 기본 서체');
  for (const f of ['assets/extras/languages.css', 'assets/extras/scenes.css', 'assets/extras/presenter.js', 'assets/extras/bg-loop.js']) {
    const t = read(f);
    assert.ok(!/Consolas,(?:'D2Coding',)?(?:ui-)?monospace|Consolas,monospace/.test(t), `${f}: 한글 서체 없는 고정폭 묶음`);
  }
  assert.ok(read('SKILL.md').includes('family=Noto+Sans+KR:wght@400;700'), '기본 글꼴 링크에 Noto Sans KR');
});

test('도구 화면은 덱 색을 빌리지 않는 무채색이고 data-ui로 어둡게 바뀐다', () => {
  const css = read('assets/deck.css'), js = read('assets/deck.js');
  assert.ok(css.includes('html[data-ui="dark"]{--ui-bg:'), '어두운 도구 화면 값');
  assert.ok(css.includes('body{margin:0;background:var(--ui-desk)'), '쪽 뒤 바탕도 도구 화면 값');
  for (const sel of ['.toolbar{', '.edit-bar{', '#outline{', '#keys{', '.fx-pop{']) {
    const i = css.indexOf(sel), r = css.slice(i, css.indexOf('}', i));
    assert.ok(i >= 0 && !/var\(--(blue|pale|ink)\)/.test(r), sel + '에 덱 색이 없어야 합니다');
  }
  assert.ok(js.includes('function deckDark()') && js.includes("if(c==='d'){cycleUi();return}"), '자동 판단과 D 키');
  assert.ok(js.includes("c.removeAttribute('data-ui')"), '저장본에는 화면 밝기 값을 남기지 않는다');
  assert.ok(read('assets/extras/presenter.js').includes("d.body.classList.toggle('lt',"), '발표자 도구도 따라 바뀐다');
});

test('SUIT는 화살표(← ↑ → ↓)를 그리지 않아 다음 글꼴의 화살표가 보인다(SUIT의 화살표는 꺾쇠 모양)', () => {
  for (const s of [read('assets/deck.css'), skill]) {
    const f = s.match(/@font-face\{font-family:'SUIT Variable'[^}]*\}/)[0];
    assert.match(f, /unicode-range:U\+0000-218F,U\+2194-FFFF/);
  }
});

test('디자인 언어의 읽는 글자(24pt 이하)는 밀도 배율(--k)을 따르고, 표지와 큰 숫자만 고정 크기다', () => {
  const css = read('assets/extras/languages.css');
  const bad = [];
  for (const m of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    if (/cover/.test(m[1])) continue;
    for (const f of m[2].matchAll(/font-size:([0-9.]+)pt/g)) if (+f[1] <= 24) bad.push(m[1].trim() + ' ' + f[1] + 'pt');
  }
  assert.deepEqual(bad, []);
  assert.match(css, /\.sw-num\{[^}]*overflow:hidden/, '큰 숫자의 줄 높이(.78)가 넘침으로 잡히지 않게');
});
