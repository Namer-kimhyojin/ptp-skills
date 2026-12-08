// ptp-budget 구글 시트판: 빈 스프레드시트에 시트를 새로 만드는 계획(sheets.js)과 처음 설정(gas.js).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const read = (p) => fs.readFileSync(new URL(`../skills/ptp-budget/google/${p}`, import.meta.url), 'utf8');

// 가짜 값. 줄 순서: 직접비 8~10행 + 소계 11행, 간접비 12~14행 + 소계 15행, 합계 16행
const LINES = [
  ['직접비', '운영', '행사 대행', 50000000], ['직접비', '운영', '장소 임차', 10000000], ['직접비', '홍보', '홍보물 제작', 5000000],
  ['간접비', '인건비', '참여인력 인건비', 30000000], ['간접비', '경비', '회의비', 2000000], ['간접비', '경비', '국내여비', 3000000],
];
const PROJECT = {
  사업명: 'OO 지원 사업', 연도: 2026, 기간: ['2026-03-01', '2026-12-31'],
  제목: '■ OO 지원 사업 (2026년도)', 기간문구: '       - 사업기간 : 2026. 3. 1. ~ 2026. 12. 31. (10개월)',
  사업비문구: '       - 사업비 : (국비) 60백만원, (시비) 40백만원',
  재원: ['국비', '시비'], 재원예산: { 국비: 60000000, 시비: 40000000 }, 지급방법: ['세금계산서', '계좌이체', '카드', '지로'], 출처: '계획서.pdf', 줄재원: false,
  lines: LINES.map(([a, b, c, d]) => ({ 비목: a, 세목: b, 세세목: c, 재단계정: '', 예산: d, 재원: {}, 근거: '계획서 예산표' })),
};

function load(extra = '') {
  const ctx = {};
  vm.createContext(ctx);
  vm.runInContext(read('lib.js') + '\n' + read('sheets.js') + '\n' + extra, ctx);
  return ctx;
}
const plan = (p = PROJECT) => JSON.parse(JSON.stringify(load().sheetPlan(JSON.parse(JSON.stringify(p))))); // vm 밖 배열로
const sheet = (pl, name) => pl.find((s) => s.name === name);
const cell = (s, a1) => {
  const m = /^([A-Z]+)(\d+)$/.exec(a1);
  const col = m[1].split('').reduce((n, ch) => n * 26 + ch.charCodeAt(0) - 64, 0);
  const v = (s.rows[Number(m[2]) - 1] || [])[col - 1];
  return v && typeof v === 'object' ? v.f : v;
};

test('시트 순서: 요약·집행현황·집행내역·예산근거·_구성(숨김)', () => {
  const pl = plan();
  assert.deepEqual(pl.map((s) => s.name), ['요약', '집행현황', '집행내역', '예산근거', '_구성']);
  assert.equal(sheet(pl, '_구성').hidden, true);
});

test('집행내역 머리글: 재원 2가지면 재원구분, 비목·세목은 머리글 칸의 배열 수식', () => {
  const s = sheet(plan(), '집행내역');
  const head = s.rows[0].map((v) => (v && typeof v === 'object' ? v.label : v));
  assert.deepEqual(head, ['연번', '비목', '세목', '세세목', '금액', '내용', '거래일', '전표제출', '결재일', '지급방법', '지급처', '재원구분', '비고', '입력자', '입력시각']);
  assert.match(cell(s, 'B1'), /^=\{"비목";ARRAYFORMULA\(IF\(D2:D="","",IFERROR\(VLOOKUP\(D2:D,\{'_구성'!C2:C,'_구성'!A2:B\},2,FALSE\),"미분류"\)\)\)\}$/);
  assert.match(cell(s, 'C1'), /,3,FALSE\)/);
  assert.equal(s.freeze, 1);
  assert.ok(s.warn.includes('B2:C'), '자동 열은 고치면 경고');
  const v = Object.fromEntries(s.validations.map((x) => [x.range, x]));
  assert.equal(v['D2:D'].ref, "'_구성'!$C$2:$C$7");
  assert.deepEqual(v['J2:J'].list, ['세금계산서', '계좌이체', '카드', '지로']);
  assert.deepEqual(v['L2:L'].list, ['국비', '시비']);
  assert.equal(v['G2:G'].date, true);
  assert.equal(v['E2:E'].positive, true);
});

test('재원이 1가지면 재원구분 열 없음', () => {
  const s = sheet(plan({ ...PROJECT, 재원: ['국비'] }), '집행내역');
  assert.ok(!s.rows[0].includes('재원구분'));
  assert.equal(s.rows[0][11], '비고');
});

test('집행현황: 열 전체 범위 SUMIFS(표 밖 행도 잡힘), 소계·합계 행', () => {
  const s = sheet(plan(), '집행현황');
  assert.equal(cell(s, 'A1'), '■ OO 지원 사업 (2026년도)');
  assert.match(cell(s, 'A3'), /사업기간 : 2026\. 3\. 1\. ~ 2026\. 12\. 31\./);
  assert.deepEqual(['C6', 'E7', 'G7', 'J7', 'M7'].map((a) => cell(s, a)), ['세세목', '예산액', '집행액', '집행예정', '예산액']);
  assert.equal(cell(s, 'C8'), '행사 대행');
  assert.equal(cell(s, 'E8'), 50000000);
  assert.equal(cell(s, 'G8'), '=SUMIFS(집행내역!$E:$E,집행내역!$D:$D,$C8,집행내역!$H:$H,"<>")');
  assert.equal(cell(s, 'B11'), '직접비 소계');
  assert.equal(cell(s, 'E11'), '=SUM(E8:E10)');
  assert.equal(cell(s, 'C13'), '회의비');
  assert.equal(cell(s, 'A16'), '합 계');
  assert.equal(cell(s, 'E16'), '=E11+E15');
  assert.equal(cell(s, 'N13'), '=IF(M13="",E13,M13)-G13-J13');
  assert.ok(s.merges.includes('A8:A11') && s.merges.includes('B8:B9') && s.merges.includes('A16:C16'));
  assert.ok(s.red.some((r) => r.range === 'H8:H16' && r.formula === '=$H8<0'));
});

test('_구성: 예산·변경예산은 집행현황 칸을 따라간다', () => {
  const s = sheet(plan(), '_구성');
  assert.deepEqual(s.rows[0], ['비목', '세목', '세세목', '예산', '변경예산', '', '지급방법', '재원']);
  assert.deepEqual(s.rows[1].slice(0, 3), ['직접비', '운영', '행사 대행']);
  assert.equal(cell(s, 'D2'), '=집행현황!E8');
  assert.equal(cell(s, 'E6'), '=IF(집행현황!M13="","",집행현황!M13)'); // 회의비 = 13행
  assert.deepEqual([cell(s, 'G2'), cell(s, 'H2'), cell(s, 'H3')], ['세금계산서', '국비', '시비']);
});

test('요약: 합계·비목 소계를 가리키고 막대·경고 수식', () => {
  const s = sheet(plan(), '요약');
  assert.equal(cell(s, 'A1'), 'OO 지원 사업');
  // 예산은 예산변경(안) M열(바꾼 줄만 반영, 나머지는 원래 예산) — 입력창 잔액·경고와 같은 기준
  assert.equal(cell(s, 'B5'), '=집행현황!M16');
  assert.equal(cell(s, 'C5'), '=집행현황!G16');
  assert.match(cell(s, 'F5'), /DATE\(2026,3,1\)/);
  assert.deepEqual([cell(s, 'A8'), cell(s, 'B8'), cell(s, 'C9')], ['직접비', '=집행현황!M11', '=집행현황!G15']);
  assert.match(cell(s, 'F8'), /^=SPARKLINE\(E8,\{"charttype","bar";"max",1;"color1","#[0-9a-f]{6}"\}\)$/);
  const flat = s.rows.flat().map((v) => (v && typeof v === 'object' ? v.f : String(v))).join(' ');
  assert.match(flat, /COUNTIFS\(집행내역!D:D,"<>",집행내역!H:H,""\)/);
  assert.ok(s.formats.some(([r, f]) => r === 'E5:F' && /%/.test(f)));
});

const rowOf = (s, label) => s.rows.findIndex((r) => r[0] === label) + 1;

test('요약: 재원이 2가지 이상이면 재원별 예산·집행·잔액, 재원 미지정, 합계', () => {
  const s = sheet(plan(), '요약');
  const h = rowOf(s, '재원');
  assert.ok(h > 0, '재원 표 머리글');
  assert.deepEqual(s.rows[h - 1], ['재원', '예산', '집행', '잔액', '집행률', '막대']);
  const g = h + 1, c = h + 2, u = h + 3, t = h + 4;
  assert.deepEqual([cell(s, `A${g}`), cell(s, `B${g}`)], ['국비', 60000000]);
  assert.equal(cell(s, `C${g}`), `=SUMIFS(집행내역!$E:$E,집행내역!$L:$L,$A${g},집행내역!$H:$H,"<>")`);
  assert.equal(cell(s, `D${g}`), `=B${g}-C${g}`);
  assert.deepEqual([cell(s, `A${c}`), cell(s, `B${c}`)], ['시비', 40000000]);
  assert.equal(cell(s, `A${u}`), '재원 미지정');
  assert.equal(cell(s, `C${u}`), '=SUMIFS(집행내역!$E:$E,집행내역!$L:$L,"",집행내역!$D:$D,"<>",집행내역!$H:$H,"<>")');
  assert.deepEqual([cell(s, `A${t}`), cell(s, `B${t}`), cell(s, `C${t}`)], ['합계', `=SUM(B${g}:B${c})`, `=SUM(C${g}:C${u})`]);
  const w = rowOf(s, '재원 미지정 건');
  assert.equal(cell(s, `B${w}`), '=COUNTIFS(집행내역!D:D,"<>",집행내역!L:L,"")');
});

test('요약: 차트 2개(비목별·재원별 예산 대비 집행) 범위는 표의 이름·예산·집행', () => {
  const s = sheet(plan(), '요약');
  assert.equal(s.charts.length, 2);
  const [b, f] = s.charts;
  assert.equal(b.title, '비목별 예산 대비 집행');
  assert.equal(b.range, 'A7:C9');
  const h = rowOf(s, '재원');
  assert.equal(f.title, '재원별 예산 대비 집행');
  assert.equal(f.range, `A${h}:C${h + 2}`);
  assert.ok(b.row >= 1 && b.col >= 8, '표 오른쪽');
});

test('요약: 재원이 1가지면 차트 1개', () => {
  const s = sheet(plan({ ...PROJECT, 재원: ['국비'], 재원예산: { 국비: 100000000 } }), '요약');
  assert.deepEqual(s.charts.map((c) => c.title), ['비목별 예산 대비 집행']);
});

test('요약: 사업정보 한 줄, 재단계정이 있으면 재단계정별 집행 표', () => {
  const p = JSON.parse(JSON.stringify(PROJECT));
  p.사업정보 = { 주관부서: 'OO팀', 정산시스템: 'e나라도움' };
  p.lines[0].재단계정 = '위탁용역비'; p.lines[4].재단계정 = '회의행사비';
  const s = sheet(plan(p), '요약');
  assert.equal(cell(s, 'A3'), '주관부서 OO팀 · 정산시스템 e나라도움');
  const h = rowOf(s, '재단계정');
  assert.ok(h > 0);
  assert.deepEqual([cell(s, `A${h + 1}`), cell(s, `A${h + 2}`)], ['위탁용역비', '회의행사비']);
  assert.equal(cell(s, `C${h + 2}`), `=SUMIFS(집행현황!$G$8:$G$14,집행현황!$D$8:$D$14,$A${h + 2})`);
  // 예산 = 예산변경(안) M열을 적은 줄은 M, 아니면 E (전체·비목 요약과 같은 기준)
  assert.equal(cell(s, `B${h + 2}`), `=SUMIFS(집행현황!$E$8:$E$14,집행현황!$D$8:$D$14,$A${h + 2},집행현황!$M$8:$M$14,"")`
    + `+SUMIFS(집행현황!$M$8:$M$14,집행현황!$D$8:$D$14,$A${h + 2},집행현황!$M$8:$M$14,"<>")`);
  assert.equal(rowOf(sheet(plan(), '요약'), '재단계정'), 0);
});

test('요약: 재원이 1가지면 재원 표 없음', () => {
  const s = sheet(plan({ ...PROJECT, 재원: ['국비'], 재원예산: { 국비: 100000000 } }), '요약');
  assert.equal(rowOf(s, '재원'), 0);
  assert.equal(rowOf(s, '재원 미지정 건'), 0);
});

test('디자인: 탭 색·격자·머리글·소계·합계·입력 칸·열 너비', () => {
  const pl = plan();
  const by = Object.fromEntries(pl.map((s) => [s.name, s]));
  for (const n of ['요약', '집행현황', '집행내역', '예산근거']) assert.match(by[n].tab || '', /^#[0-9a-f]{6}$/, n + ' 탭 색');
  assert.equal(by['요약'].grid, false);
  assert.equal(by['집행현황'].grid, false);
  assert.notEqual(by['집행내역'].grid, false, '입력 시트는 격자 유지');
  const style = (s, range) => s.styles.find((x) => x.range === range) || {};
  const L = by['집행내역'];
  assert.ok(style(L, 'A1:O1').bg && style(L, 'A1:O1').color, '집행내역 머리글 색');
  assert.ok(style(L, 'B2:C').color, '자동으로 채워지는 열은 흐린 글자');
  assert.ok(L.widths.D >= 140 && L.widths.M >= 180, '세세목·비고 열은 넓게');
  const S = by['집행현황'];
  assert.ok(style(S, 'A6:O7').bg, '집행현황 머리글');
  assert.ok(style(S, 'A11:O11').bg && style(S, 'A15:O15').bg, '소계 줄');
  assert.ok(style(S, 'A16:O16').bg, '합계 줄');
  assert.notEqual(style(S, 'A16:O16').bg, style(S, 'A11:O11').bg, '합계는 소계보다 진하게');
  assert.ok(style(S, 'J8:J10').bg && style(S, 'M8:M10').bg, '직접 적는 칸(집행예정·변경안)은 표시');
  const Y = by['요약'];
  assert.ok(style(Y, 'A1').size >= 14, '제목 크게');
  assert.ok(Y.red.some((r) => r.range.startsWith('B') && /0/.test(r.formula)), '경고 건수가 0보다 크면 표시');
});

test('예산근거: 줄마다 예산·근거, 합계', () => {
  const s = sheet(plan(), '예산근거');
  assert.deepEqual(s.rows[0], ['출처', '계획서.pdf']);
  assert.deepEqual(s.rows[2], ['순번', '비목', '세목', '세세목', '예산', '재단계정', '근거']);
  assert.deepEqual(s.rows[3], [1, '직접비', '운영', '행사 대행', 50000000, '', '계획서 예산표']);
  assert.deepEqual(s.rows.at(-1).slice(0, 5), ['합계', '', '', '', 100000000]);
});

// ---------- 처음 설정: 빈 스프레드시트에 만들기 ----------

function blankWorld() {
  const log = [];
  const sheets = [];
  const mk = (name) => {
    const sh = {
      name, v: {}, f: {}, hidden: false, prot: [], dv: {}, fmt: {}, merges: [], frozen: 0, cf: [], style: {}, widths: {}, heights: {}, tab: null, noGrid: false,
      charts: [],
      newChart: () => {
        const ch = { opts: {} };
        const b = { asBarChart: () => b, addRange: (r) => { ch.range = r.key; return b; }, setNumHeaders: (n) => { ch.headers = n; return b; },
          setPosition: (r, c) => { ch.row = r; ch.col = c; return b; }, setOption: (k, v) => { ch.opts[k] = v; return b; }, build: () => ch };
        return b;
      },
      insertChart: (ch) => { sh.charts.push(ch); },
      getCharts: () => sh.charts.slice(),
      removeChart: (ch) => { sh.charts = sh.charts.filter((x) => x !== ch); },
      getName: () => name,
      getLastRow: () => Math.max(0, ...Object.keys(sh.v).map((k) => Number(k.split(',')[0]))),
      getLastColumn: () => Math.max(0, ...Object.keys(sh.v).map((k) => Number(k.split(',')[1]))),
      getMaxRows: () => 1000,
      insertRowsAfter: () => {},
      getRange: (a, b, nr = 1, nc = 1) => {
        const key = typeof a === 'string' ? a : `${a},${b},${nr},${nc}`;
        return {
          key,
          setValues: (g) => g.forEach((line, i) => line.forEach((x, j) => {
            const k = `${a + i},${b + j}`;
            if (typeof x === 'string' && x[0] === '=') { // 수식: 값은 계산 결과(머리글 배열 수식이면 머리글 글자)
              sh.f[k] = x;
              sh.v[k] = (/^=\{"([^"]+)";/.exec(x) || [])[1] || '(계산값)';
            } else if (x !== '') sh.v[k] = x;
          })),
          getValues: () => Array.from({ length: nr }, (_, i) => Array.from({ length: nc }, (_, j) => sh.v[`${a + i},${b + j}`] ?? '')),
          getFormulas: () => Array.from({ length: nr }, (_, i) => Array.from({ length: nc }, (_, j) => sh.f[`${a + i},${b + j}`] ?? '')),
          getRichTextValues: () => Array.from({ length: nr }, () => Array.from({ length: nc }, () => ({ getLinkUrl: () => null }))),
          setFormula: (f) => { sh.f[`${a},${b}`] = f; sh.v[`${a},${b}`] = '(계산값)'; },
          setNumberFormat: (f) => { sh.fmt[key] = f; return this; },
          merge: () => { sh.merges.push(key); },
          setFontWeight: () => {},
          setBackground: (c) => { (sh.style[key] ||= {}).bg = c; },
          setDataValidation: (rule) => { sh.dv[key] = rule; },
          protect: () => { const p = { range: key, warn: false, setWarningOnly(w) { this.warn = w; return this; } }; sh.prot.push(p); return p; },
          applyRowBanding: () => { const bd = {}; sh.banding = bd; const self = { setHeaderRowColor: (c) => { bd.head = c; return self; }, setFirstRowColor: (c) => { bd.first = c; return self; }, setSecondRowColor: (c) => { bd.second = c; return self; } }; return self; },
          setFontColor: (c) => { (sh.style[key] ||= {}).color = c; },
          setFontSize: (n) => { (sh.style[key] ||= {}).size = n; },
          setHorizontalAlignment: (a) => { (sh.style[key] ||= {}).align = a; },
          setVerticalAlignment: (a) => { (sh.style[key] ||= {}).valign = a; },
          setWrap: (x) => { (sh.style[key] ||= {}).wrap = x; },
          setBorder: (...a) => { (sh.style[key] ||= {}).border = a; },
        };
      },
      setFrozenRows: (n) => { sh.frozen = n; },
      hideSheet: () => { sh.hidden = true; },
      setColumnWidth: (c, w) => { sh.widths[c] = w; },
      setRowHeight: (r, h) => { sh.heights[r] = h; },
      setTabColor: (c) => { sh.tab = c; },
      setHiddenGridlines: (x) => { sh.noGrid = x; },
      setFrozenColumns: (n) => { sh.frozenCols = n; },
      getConditionalFormatRules: () => sh.cf.slice(),
      setConditionalFormatRules: (r) => { sh.cf = r; },
    };
    return sh;
  };
  sheets.push(mk('시트1'));
  const state = { active: null, alerts: [], props: {} };
  const builder = () => {
    const rule = {};
    const b = {
      requireValueInList: (l) => { rule.list = l; return b; },
      requireValueInRange: (r) => { rule.ref = r; return b; },
      requireDate: () => { rule.date = true; return b; },
      requireNumberGreaterThan: (n) => { rule.gt = n; return b; },
      setAllowInvalid: (x) => { rule.allowInvalid = x; return b; },
      setHelpText: () => b,
      whenFormulaSatisfied: (f) => { rule.formula = f; return b; },
      setFontColor: () => b,
      setBackground: () => b,
      setRanges: (r) => { rule.ranges = r; return b; },
      build: () => rule,
    };
    return b;
  };
  const evid = { getId: () => 'root1', getName: () => '증빙', isTrashed: () => false };
  const folder = { getFoldersByName: () => ({ hasNext: () => false }), createFolder: () => evid };
  const ss = {
    getId: () => 'ss1',
    getSheetByName: (n) => sheets.find((s) => s.name === n) || null,
    getSheets: () => sheets.slice(),
    insertSheet: (n) => { const s = mk(n); sheets.push(s); return s; },
    deleteSheet: (s) => { sheets.splice(sheets.indexOf(s), 1); log.push(['delete', s.name]); },
    getRange: (a1) => { // 실제처럼: 없는 시트를 가리키면 '범위를 찾을 수 없습니다'
      const m = /^'?([^'!]+)'?!/.exec(a1);
      if (m && !sheets.some((s) => s.name === m[1])) throw new Error('범위를 찾을 수 없습니다.');
      return { a1 };
    },
    setSpreadsheetTimeZone: () => {},
    getSpreadsheetTimeZone: () => 'Asia/Seoul',
    setActiveSheet: (s) => { state.active = s; return s; },
    moveActiveSheet: (pos) => { sheets.splice(sheets.indexOf(state.active), 1); sheets.splice(pos - 1, 0, state.active); },
  };
  const ctx = {
    SpreadsheetApp: {
      getActiveSpreadsheet: () => ss, flush: () => {},
      newDataValidation: builder, newConditionalFormatRule: builder,
      BandingTheme: { LIGHT_GREY: 'g' }, BorderStyle: { SOLID: 'solid', SOLID_MEDIUM: 'medium' },
      getUi: () => ({ alert: (t) => state.alerts.push(t) }),
    },
    DriveApp: { getFolderById: () => evid, getFileById: () => ({ getParents: () => ({ hasNext: () => true, next: () => folder }) }), getRootFolder: () => folder },
    LockService: { getDocumentLock: () => ({ tryLock: () => true, releaseLock: () => {} }) },
    PropertiesService: {
      getDocumentProperties: () => ({ getProperty: (k) => state.props[k] ?? null, setProperty: (k, v) => { state.props[k] = v; } }),
      getUserProperties: () => ({ getProperty: () => null, setProperty: () => {} }),
    },
    Session: { getActiveUser: () => ({ getEmail: () => '담당자A' }) },
    Utilities: { formatDate: () => '2026-12-08 10:00' },
  };
  return { ctx, sheets, state, log };
}

function run(w, project) {
  vm.createContext(w.ctx);
  const pj = project === undefined ? '' : `var PROJECT = ${JSON.stringify(project)};`;
  vm.runInContext(read('lib.js') + '\n' + read('sheets.js') + '\n' + read('gas.js') + '\n' + pj, w.ctx);
}

test('처음 설정: 빈 시트에 시트를 만들고 빈 시트1은 지우고 _구성은 숨긴다', () => {
  const w = blankWorld();
  run(w, PROJECT);
  w.ctx.setup();
  assert.deepEqual(w.sheets.map((s) => s.name), ['요약', '집행현황', '집행내역', '예산근거', '_구성']);
  const by = Object.fromEntries(w.sheets.map((s) => [s.name, s]));
  assert.equal(by['_구성'].hidden, true);
  assert.equal(by['집행내역'].v['1,1'], '연번');
  assert.equal(by['집행내역'].v['1,2'], '비목');
  assert.match(by['집행내역'].f['1,2'], /^=\{"비목";ARRAYFORMULA/);
  assert.equal(by['집행현황'].f['8,7'], '=SUMIFS(집행내역!$E:$E,집행내역!$D:$D,$C8,집행내역!$H:$H,"<>")');
  assert.equal(by['집행내역'].frozen, 1);
  assert.equal(by['집행내역'].dv['D2:D'].ref.a1, "'_구성'!$C$2:$C$7");
  assert.equal(by['집행내역'].prot[0].warn, true);
  assert.ok(by['집행현황'].merges.includes('A8:A11'));
  assert.equal(by['집행현황'].cf.length, 2);
  assert.match(w.state.alerts[0], /설정 완료/);
});

test('처음 설정: 디자인(탭 색·격자 숨김·머리글 색·열 너비)을 시트에 입힌다', () => {
  const w = blankWorld();
  run(w, PROJECT);
  w.ctx.setup();
  const by = Object.fromEntries(w.sheets.map((s) => [s.name, s]));
  assert.ok(by['요약'].tab && by['집행내역'].tab);
  assert.equal(by['요약'].noGrid, true);
  assert.equal(by['집행내역'].noGrid, false);
  assert.ok(by['집행내역'].style['A1:O1'].bg);
  assert.ok(by['집행내역'].widths[4] >= 140); // 세세목(D)
  assert.ok(by['집행내역'].banding && by['집행내역'].banding.second);
  assert.ok(by['집행현황'].style['A16:O16'].bg);
  assert.equal(by['요약'].charts.length, 2);
  assert.equal(by['요약'].charts[0].opts.title, '비목별 예산 대비 집행');
  assert.equal(by['요약'].charts[0].range, 'A7:C9');
});

test('처음 설정을 다시 그려도 차트가 두 벌이 되지 않는다', () => {
  const w = blankWorld();
  run(w, PROJECT);
  w.ctx.setup();
  const y = w.sheets.find((s) => s.name === '요약');
  w.ctx.build_();
  assert.equal(y.charts.length, 2);
});

test('처음 설정을 다시 눌러도 만든 시트를 덮어쓰지 않는다', () => {
  const w = blankWorld();
  run(w, PROJECT);
  w.ctx.setup();
  const L = w.sheets.find((s) => s.name === '집행내역');
  L.v['2,4'] = '회의비';
  w.ctx.setup();
  assert.equal(L.v['2,4'], '회의비');
  assert.equal(w.sheets.length, 5);
});

test('처음 설정이 중간에 실패하면 다시 눌렀을 때 마저 만든다', () => {
  const w = blankWorld();
  run(w, PROJECT);
  const real = w.ctx.SpreadsheetApp.newConditionalFormatRule;
  w.ctx.SpreadsheetApp.newConditionalFormatRule = () => { throw new Error('일시 오류'); }; // 집행현황 도중 실패
  assert.throws(() => w.ctx.setup(), /일시 오류/);
  assert.ok(w.sheets.some((s) => s.name === '집행내역')); // 시트는 이미 생겼다
  w.ctx.SpreadsheetApp.newConditionalFormatRule = real;
  w.ctx.setup();
  assert.deepEqual(w.sheets.map((s) => s.name), ['요약', '집행현황', '집행내역', '예산근거', '_구성']);
  const st = w.sheets.find((s) => s.name === '집행현황');
  assert.equal(st.cf.length, 2); // 다시 만들어도 규칙이 겹치지 않는다
  assert.equal(w.sheets.find((s) => s.name === '_구성').hidden, true);
  // 다 만든 뒤에는 다시 눌러도 건드리지 않는다
  const L = w.sheets.find((s) => s.name === '집행내역');
  L.v['1,1'] = '바꾼 머리글';
  w.ctx.setup();
  assert.equal(L.v['1,1'], '바꾼 머리글');
});

test('글로 들어갈 칸이 =, +, - 로 시작하면 글로 둔다', () => {
  const w = blankWorld();
  run(w, { ...PROJECT, lines: PROJECT.lines.map((x, i) => (i === 0 ? { ...x, 세세목: '-행사 대행' } : x)) });
  w.ctx.setup();
  const st = w.sheets.find((s) => s.name === '집행현황');
  assert.equal(st.v['8,3'], "'-행사 대행");
});

test('사업 정보 없이 붙여넣은 스크립트로는 빈 시트에 만들지 않고 안내', () => {
  const w = blankWorld();
  run(w);
  assert.throws(() => w.ctx.setup(), /스킬에서 만든 사업비메뉴\.gs/);
  assert.deepEqual(w.sheets.map((s) => s.name), ['시트1']);
});

test('만든 집행내역에 바로 저장된다(첫 줄 = 2행, 연번 1)', () => {
  const w = blankWorld();
  run(w, PROJECT);
  w.ctx.setup();
  // _구성 예산 칸은 실제 시트에선 수식 값 — 여기선 숫자를 넣어 둔다
  const cfg = w.sheets.find((s) => s.name === '_구성');
  for (let r = 2; r <= 7; r++) cfg.v[`${r},4`] = LINES[r - 2][3];
  const res = w.ctx.saveEntry({ 세세목: '회의비', 거래일: '2026-03-15', 지급처: '가나식당', 금액: 84000, 내용: '다과', 지급방법: '카드', 재원구분: '국비', files: [] });
  assert.deepEqual([res.row, res.연번], [2, 1]);
  const L = w.sheets.find((s) => s.name === '집행내역');
  assert.equal(L.v['2,4'], '회의비');
  assert.equal(L.v['2,12'], '국비');
  assert.match(L.f['1,2'], /^=\{"비목"/); // 머리글 배열 수식은 그대로
});
