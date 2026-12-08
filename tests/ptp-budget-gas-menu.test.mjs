// ptp-budget 구글 시트판: 시트 메뉴(gas.js)를 가짜 구글 객체로 시험한다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const plain = (x) => JSON.parse(JSON.stringify(x));
const read = (p) => fs.readFileSync(new URL(`../skills/ptp-budget/google/${p}`, import.meta.url), 'utf8');

// ---------- 가짜 구글 ----------
function iter(list) {
  let i = 0;
  return { hasNext: () => i < list.length, next: () => list[i++] };
}

let seq = 0;
class FFile {
  constructor(name, parent) { this.id = `file${++seq}`; this.name = name; this.parent = parent; this.locked = false; this.owner = '담당자B'; }
  getId() { return this.id; }
  getName() { return this.name; }
  setName(n) { if (this.locked) throw new Error('권한 없음'); this.name = n; }
  isTrashed() { return false; }
  getOwner() { return { getEmail: () => this.owner }; }
  getParents() { return iter([this.parent]); }
  moveTo(f) {
    if (this.locked) throw new Error('권한 없음');
    this.parent.files = this.parent.files.filter((x) => x !== this);
    f.files.push(this);
    this.parent = f;
  }
}
class FFolder {
  constructor(name) { this.id = `folder${++seq}`; this.name = name; this.folders = []; this.files = []; this.trashed = false; }
  isTrashed() { return this.trashed; }
  getId() { return this.id; }
  getName() { return this.name; }
  getFoldersByName(n) { return iter(this.folders.filter((f) => f.name === n)); }
  createFolder(n) { const f = new FFolder(n); this.folders.push(f); return f; }
  getFiles() { return iter(this.files.slice()); }
  getFolders() { return iter(this.folders.slice()); }
  createFile(blob) { const f = new FFile(blob.name, this); this.files.push(f); return f; }
  path(names) { return names.reduce((cur, n) => cur && cur.folders.find((f) => f.name === n), this); }
}

class FSheet {
  constructor(name, rows = [], formulas = []) { this.name = name; this.v = rows.map((r) => r.slice()); this.f = formulas.map((r) => r.slice()); this.active = null; }
  getName() { return this.name; }
  at(r, c) { return (this.v[r - 1] || [])[c - 1]; }
  put(r, c, val, fml = '') {
    while (this.v.length < r) this.v.push([]);
    while (this.f.length < r) this.f.push([]);
    this.v[r - 1][c - 1] = val;
    this.f[r - 1][c - 1] = fml;
  }
  getLastRow() {
    for (let r = this.v.length; r >= 1; r--) {
      if ((this.v[r - 1] || []).some((x) => x !== '' && x !== undefined && x !== null) ||
        (this.f[r - 1] || []).some((x) => x)) return r;
    }
    return 0;
  }
  getLastColumn() { return Math.max(0, ...this.v.map((r) => r.length)); }
  getMaxRows() { return this.maxRows ?? 1000; }
  insertRowsAfter(after, n) { this.maxRows = this.getMaxRows() + n; }
  getRange(r, c, nr = 1, nc = 1) {
    const sh = this;
    if (r + nr - 1 > this.getMaxRows()) throw new Error('범위 좌표가 시트 크기를 벗어납니다.'); // 실제처럼 격자 밖은 안 됨
    const grid = (src, def) => Array.from({ length: nr }, (_, i) => Array.from({ length: nc }, (_, j) => {
      const x = (src[r - 1 + i] || [])[c - 1 + j];
      return x === undefined || x === null ? def : x;
    }));
    return {
      getRow: () => r,
      getValues: () => grid(sh.v, ''),
      getFormulas: () => grid(sh.f, ''),
      setValue: (val) => sh.put(r, c, val),
      setFormula: (fml) => sh.put(r, c, `(계산값)`, fml),
      setValues: (g) => { sh.writes = (sh.writes || 0) + 1; g.forEach((line, i) => line.forEach((val, j) => (typeof val === 'string' && val[0] === '=' ? sh.put(r + i, c + j, '(계산값)', val) : sh.put(r + i, c + j, val)))); },
      getRichTextValues: () => Array.from({ length: nr }, (_, i) => Array.from({ length: nc }, (_, j) => ({ getLinkUrl: () => (sh.links || {})[`${r + i},${c + j}`] || null }))),
      setNumberFormat: (fmt) => { (sh.fmt ||= {})[`${r},${c},${nr},${nc}`] = fmt; },
    };
  }
  clearContents() { this.v = []; this.f = []; }
  hideSheet() { this.hidden = true; }
  getActiveRange() { return this.active; }
}

const COLS = ['연번', '비목', '세목', '세세목', '금액', '내용', '거래일', '전표제출', '결재일', '지급방법', '지급처', '재원구분', '비고', '입력자', '입력시각'];
const c = (name) => COLS.indexOf(name) + 1;

function world({ lockOk = true, email = '담당자A', ready = true } = {}) {
  const drive = new FFolder('내 드라이브');
  const project = drive.createFolder('사업비');
  const ssFile = project.createFile({ name: '사업비현황' });
  const ledger = new FSheet('집행내역', [COLS]);
  // 2행: 기존 집행 1건, 3~5행: 비목·세목·연번 수식만 있는 빈 행
  for (let r = 2; r <= 5; r++) {
    ledger.put(r, c('연번'), r - 1, '=ROW()-1');
    ledger.put(r, c('비목'), r === 2 ? '간접비' : '', '=IFERROR(VLOOKUP(…))');
    ledger.put(r, c('세목'), r === 2 ? '경비' : '', '=IFERROR(VLOOKUP(…))');
  }
  ledger.put(2, c('연번'), 1);
  ledger.put(2, c('세세목'), '회의비');
  ledger.put(2, c('금액'), 1000000);
  ledger.put(2, c('지급처'), '가나식당');
  const config = new FSheet('_구성', [
    ['비목', '세목', '세세목', '예산', '변경예산', '', '지급방법', '재원'],
    ['직접비', '운영', '행사 대행', 50000000, '', '', '카드', '국비'],
    ['간접비', '경비', '회의비', 2000000, '', '', '계좌이체', '시비'],
  ]);
  const summary = new FSheet('요약', [['OO 지원 사업'], ['기준일'], [], ['구분', '예산', '집행', '잔액', '집행률', '기간 경과율'],
    ['전체', 1, 0, 1, 0, 0], [], ['비목', '예산', '집행', '잔액', '집행률', '막대'], ['직접비', 1, 0, 1, 0], ['간접비', 1, 0, 1, 0], [],
    ['경고', '건수']]);
  const sheets = [ledger, config, summary];
  const props = { doc: {}, user: {} };
  const state = { lockOk: true, menu: [], released: 0, sidebar: null, alerts: [], answers: [], prompts: [] };
  const ss = {
    getId: () => ssFile.id,
    getSheetByName: (n) => sheets.find((s) => s.name === n) || null,
    insertSheet: (n) => { const s = new FSheet(n); sheets.push(s); return s; },
    getSpreadsheetTimeZone: () => 'Asia/Seoul',
    setSpreadsheetTimeZone: () => {},
    getActiveSheet: () => ledger,
    getSheets: () => sheets,
    setActiveSheet: (sh) => { state.activeSheet = sh; return sh; },
    moveActiveSheet: (pos) => { const i = sheets.indexOf(state.activeSheet); sheets.splice(i, 1); sheets.splice(pos - 1, 0, state.activeSheet); },
  };
  const store = (o) => ({ getProperty: (k) => o[k] ?? null, setProperty: (k, v) => { o[k] = v; } });
  const ctx = {
    SpreadsheetApp: {
      getActiveSpreadsheet: () => ss,
      flush: () => {},
      getUi: () => ({
        createMenu: (title) => {
          const m = { title, items: [], addItem(label, fn) { this.items.push([label, fn]); return this; }, addSeparator() { return this; }, addToUi() { state.menu.push(this); } };
          return m;
        },
        showSidebar: (h) => { state.sidebar = h; },
        alert: (t) => state.alerts.push(t),
        prompt: (title, msg) => { // answers 에서 하나씩(null = 취소)
          state.prompts.push(msg);
          const a = state.answers.shift();
          return { getSelectedButton: () => (a === null || a === undefined ? 'CANCEL' : 'OK'), getResponseText: () => String(a ?? '') };
        },
        Button: { OK: 'OK', CANCEL: 'CANCEL' },
        ButtonSet: { OK_CANCEL: 'OK_CANCEL' },
      }),
    },
    DriveApp: {
      getFileById: (id) => [ssFile].find((f) => f.id === id),
      getFolderById: (id) => {
        const walk = (f) => (f.id === id ? f : f.folders.map(walk).find(Boolean));
        const hit = walk(drive);
        if (!hit) throw new Error('없음');
        return hit;
      },
      getRootFolder: () => drive,
    },
    Utilities: {
      formatDate: (d, tz, fmt) => (fmt === 'yyyy-MM-dd' ? d.toISOString().slice(0, 10) : '2026-12-08 10:00'),
      base64Decode: (s) => Array.from(Buffer.from(s, 'base64')),
      newBlob: (bytes, mime, name) => ({ name, bytes, mime }),
    },
    LockService: { getDocumentLock: () => ({
      tryLock: () => { const f = state.onLock; state.onLock = null; if (f) f(); return state.lockOk; }, // onLock = 잠그는 사이 남이 한 일
      releaseLock: () => { state.released++; },
    }) },
    PropertiesService: { getDocumentProperties: () => store(props.doc), getUserProperties: () => store(props.user) },
    Session: { getActiveUser: () => ({ getEmail: () => email }) },
    HtmlService: { createHtmlOutput: (s) => ({ html: s, setTitle(t) { this.title = t; return this; } }) },
  };
  vm.createContext(ctx);
  vm.runInContext(read('lib.js') + '\n' + read('gas.js') + '\nvar SIDEBAR_HTML = "<body data-mode=\\"entry\\">";', ctx);
  if (ready) ctx.setup();
  state.lockOk = lockOk; // 처음 설정은 끝난 상태에서 시험
  state.released = 0;
  return { ctx, ledger, project, state, sheets, props, drive };
}

const FORM = { 세세목: '회의비', 거래일: '2026-03-15', 지급처: '㈜가나식당', 금액: 84000, 내용: '다과', 지급방법: '카드',
  files: [{ name: '영수증.PDF', mimeType: 'application/pdf', data: Buffer.from('pdf').toString('base64') }] };

test('메뉴 사업비에 8개', () => {
  const w = world();
  w.ctx.onOpen();
  assert.equal(w.state.menu[0].title, '사업비');
  assert.deepEqual(w.state.menu[0].items.map((x) => x[1]), ['setup', 'showEntryForm', 'attachEvidence', 'runChecksMenu', 'tidyEvidenceMenu',
    'requestChangeMenu', 'approveChangeMenu', 'rejectChangeMenu']);
});

// ---------- 예산변경 메뉴 ----------
// 집행현황: 4행 사업비 문구, 8행 행사 대행(예산 E·변경안 M), 9행 회의비. 요약: 재원 표(국비·시비)
function withStatus(w, m8 = '', m9 = '') {
  const st = new FSheet('집행현황');
  st.put(4, 1, '       - 사업비 : (국비) 30백만원, (시비) 22백만원');
  st.put(6, 3, '세세목');
  st.put(8, 3, '행사 대행'); st.put(8, 5, 50000000); st.put(8, 13, m8);
  st.put(9, 3, '회의비'); st.put(9, 5, 2000000); st.put(9, 13, m9);
  w.sheets.push(st);
  const sum = w.sheets.find((s) => s.name === '요약');
  [['재원', '예산', '집행'], ['국비', 30000000, 0], ['시비', 22000000, 0], ['재원 미지정', '', 0], ['합계', 52000000, 0]]
    .forEach((r, i) => r.forEach((v, j) => sum.put(13 + i, j + 1, v)));
  return st;
}
const hist = (w) => w.sheets.find((s) => s.name === '예산변경이력');

test('예산변경 요청 기록 → 승인 반영: 예산액을 바꾸고 (안)을 비우고 이력은 승인', () => {
  const w = world();
  const st = withStatus(w, 45000000, 7000000);
  w.state.answers = ['행사 축소'];
  assert.deepEqual(plain(w.ctx.requestChangeMenu()), { 차수: 1, 세세목: 2 });
  const h = hist(w);
  assert.deepEqual(h.v[0], [...w.ctx.CHANGE_HEAD]);
  assert.equal(h.v.filter((r) => r[1] === '요청').length, 2);
  w.state.answers = ['2026-12-20', 'OO과-123'];
  const res = w.ctx.approveChangeMenu();
  assert.equal(res.차수, 1);
  assert.deepEqual([st.at(8, 5), st.at(8, 13), st.at(9, 5), st.at(9, 13)], [45000000, '', 7000000, '']);
  assert.ok(h.v.filter((r) => r[0] === 1).every((r) => r[1] === '승인' && r[3] === '2026-12-20' && r[4] === 'OO과-123'));
  assert.equal(st.at(4, 1), '       - 사업비 : (국비) 30백만원, (시비) 22백만원'); // 총액 그대로 → 문구 그대로
  assert.equal(w.state.released, 2);
});

test('예산변경 총액이 바뀌면 재원별 금액을 묻고 요약·사업비 문구를 고침', () => {
  const w = world();
  const st = withStatus(w, 55000000);
  w.state.answers = ['협약변경 증액'];
  w.ctx.requestChangeMenu();
  w.state.answers = ['2026-12-20', '', '33000000', '20000000'];
  assert.throws(() => w.ctx.approveChangeMenu(), /합/);
  assert.equal(st.at(8, 5), 50000000);
  w.state.answers = ['2026-12-20', '', '33,000,000', '24000000'];
  w.ctx.approveChangeMenu();
  const sum = w.sheets.find((s) => s.name === '요약');
  assert.deepEqual([sum.at(14, 2), sum.at(15, 2)], [33000000, 24000000]);
  assert.equal(st.at(4, 1), '       - 사업비 : (국비) 33백만원, (시비) 24백만원');
  assert.equal(st.at(8, 5), 55000000);
});

test('예산변경 승인 중 요청이 바뀌면(총액은 같아도) 반영하지 않음', () => {
  const w = world();
  const st = withStatus(w, 45000000, 7000000);
  w.state.answers = ['행사 축소'];
  w.ctx.requestChangeMenu();
  w.state.answers = ['2026-12-20', ''];
  w.state.onLock = () => { // 잠그는 사이 남이 같은 총액으로 나눔만 바꿔 다시 요청
    st.put(8, 13, 46000000); st.put(9, 13, 6000000);
    hist(w).v.forEach((r) => {
      if (r[0] !== 1) return;
      r[9] = r[7] === '행사 대행' ? 46000000 : 6000000;
      r[10] = r[9] - r[8];
    });
  };
  assert.throws(() => w.ctx.approveChangeMenu(), /바뀌었/);
  assert.deepEqual([st.at(8, 5), st.at(9, 5)], [50000000, 2000000]);
});

test('예산변경 반려: (안) 비우고 예산은 그대로, 취소하면 아무것도 안 함', () => {
  const w = world();
  const st = withStatus(w, 45000000, 7000000);
  w.state.answers = [null];
  assert.equal(w.ctx.requestChangeMenu(), null);
  assert.equal(hist(w), undefined);
  w.state.answers = ['행사 축소'];
  w.ctx.requestChangeMenu();
  w.state.answers = ['전담기관 반려'];
  assert.equal(w.ctx.rejectChangeMenu().차수, 1);
  assert.deepEqual([st.at(8, 5), st.at(8, 13), st.at(9, 13)], [50000000, '', '']);
  assert.ok(hist(w).v.filter((r) => r[0] === 1).every((r) => r[1] === '반려'));
  w.state.answers = ['2026/12/20'];
  assert.throws(() => w.ctx.approveChangeMenu(), /YYYY-MM-DD/);
});

test('집행 건 저장: 빈 행·다음 연번·입력자·증빙 폴더·링크', () => {
  const w = world();
  const res = w.ctx.saveEntry(structuredClone(FORM));
  assert.equal(res.row, 3);
  assert.equal(res.연번, 2);
  const L = w.ledger;
  assert.equal(L.at(3, c('연번')), 2);
  assert.equal(L.at(3, c('세세목')), '회의비');
  assert.equal(L.at(3, c('금액')), 84000);
  assert.equal(L.at(3, c('거래일')), '2026-03-15');
  assert.equal(L.at(3, c('입력자')), '담당자A');
  assert.equal(L.at(3, c('입력시각')), '2026-12-08 10:00');
  const folder = w.project.path(['증빙', '2_간접비', '01_회의비']);
  assert.ok(folder, '증빙 폴더');
  assert.equal(folder.files[0].name, '0002_20260315_회의비_가나식당_84000.pdf');
  assert.equal(L.f[2][c('비고') - 1], `=HYPERLINK("https://drive.google.com/file/d/${folder.files[0].id}/view","0002_20260315_회의비_가나식당_84000.pdf")`);
  assert.equal(L.f[2][c('비목') - 1], '=IFERROR(VLOOKUP(…))'); // 자동 수식 열은 그대로
  assert.equal(w.state.released, 1);
});

test('누가 다음 행에 먼저 쓰고 있으면 그 다음 행에 저장', () => {
  const w = world();
  w.ledger.put(3, c('지급처'), '입력 중');
  const res = w.ctx.saveEntry(structuredClone(FORM));
  assert.equal(res.row, 4);
  assert.equal(w.ledger.at(3, c('지급처')), '입력 중');
});

test('두 번 저장하면 다른 행·다른 연번', () => {
  const w = world();
  const a = w.ctx.saveEntry({ ...structuredClone(FORM), files: [] });
  const b = w.ctx.saveEntry({ ...structuredClone(FORM), 금액: 90000, files: [] });
  assert.deepEqual([a.row, a.연번, b.row, b.연번], [3, 2, 4, 3]);
});

test('표 끝까지 차면 마지막 행 아래에 저장', () => {
  const w = world();
  for (let r = 3; r <= 5; r++) w.ledger.put(r, c('세세목'), '회의비');
  assert.equal(w.ctx.saveEntry({ ...structuredClone(FORM), files: [] }).row, 6);
});

test('잠금을 못 잡으면 저장하지 않고 안내', () => {
  const w = world({ lockOk: false });
  assert.throws(() => w.ctx.saveEntry(structuredClone(FORM)), /다른 분이 저장 중입니다/);
  assert.equal(w.ledger.at(3, c('세세목')), undefined);
});

test('시트 행이 모자라면 늘려서 저장(새 시트는 1,000행)', () => {
  const w = world();
  w.ledger.maxRows = 5;
  for (let r = 3; r <= 5; r++) w.ledger.put(r, c('세세목'), '회의비');
  const res = w.ctx.saveEntry({ ...structuredClone(FORM), files: [] });
  assert.equal(res.row, 6);
  assert.equal(w.ledger.at(6, c('금액')), 84000);
});

test('잠그는 사이 남이 같은 예산을 쓰면 잠금 안에서 다시 확인한다', () => {
  const w = world();
  // 예산 2,000,000 · 이미 1,000,000 → 900,000 은 처음엔 되지만, 그 사이 남이 500,000 을 넣는다
  w.state.onLock = () => { w.ledger.put(3, c('세세목'), '회의비'); w.ledger.put(3, c('금액'), 500000); };
  const res = w.ctx.saveEntry({ ...structuredClone(FORM), 금액: 900000, files: [] });
  assert.equal(res.needConfirm, true);
  assert.equal(res.balance.after, -400000);
  assert.equal(w.ledger.at(4, c('세세목')), undefined);
  assert.equal(w.state.released, 1);
});

test('삭제한 행의 연번은 다시 쓰지 않는다(남은 증빙이 새 건에 붙지 않게)', () => {
  const w = world();
  w.ctx.saveEntry({ ...structuredClone(FORM), files: [] }); // 3행 = 2번
  const b = w.ctx.saveEntry({ ...structuredClone(FORM), 금액: 90000, files: [] }); // 4행 = 3번
  assert.equal(b.연번, 3);
  w.ledger.v[3] = []; w.ledger.f[3] = []; // 4행(3번) 지움
  const n = w.ctx.saveEntry({ ...structuredClone(FORM), 금액: 95000, files: [] });
  assert.equal(n.연번, 4);
});

test('잔액이 모자라면 확인을 받고, force 면 저장', () => {
  const w = world();
  const big = { ...structuredClone(FORM), 금액: 1500000, files: [] };
  const r1 = w.ctx.saveEntry(big);
  assert.equal(r1.needConfirm, true);
  assert.equal(r1.balance.after, -500000);
  assert.equal(w.ledger.at(3, c('세세목')), undefined);
  assert.equal(w.ctx.saveEntry({ ...big, force: true }).row, 3);
});

test('같은 지급처·금액·거래일 건이 있으면 확인을 받고, forceDup 이면 저장', () => {
  const w = world();
  const f = { ...structuredClone(FORM), files: [] };
  assert.equal(w.ctx.saveEntry(f).row, 3);
  const r = w.ctx.saveEntry({ ...f, 지급처: '㈜가나 식당' });
  assert.equal(r.needConfirm, true);
  assert.deepEqual([r.dup.row, r.dup.연번], [3, 2]);
  assert.equal(w.ledger.at(4, c('세세목')), undefined);
  assert.equal(w.state.released, 2);
  assert.equal(w.ctx.saveEntry({ ...f, forceDup: true }).row, 4);
});

test('50MB 넘는 파일은 막는다', () => {
  const w = world();
  const huge = { ...structuredClone(FORM), files: [{ name: 'big.pdf', data: 'A'.repeat(70 * 1024 * 1024) }] };
  assert.throws(() => w.ctx.saveEntry(huge), /50MB/);
});

test('이메일이 없으면 폼에서 받은 이름을 쓰고 기억한다', () => {
  const w = world({ email: '' });
  w.ctx.saveEntry({ ...structuredClone(FORM), files: [], userName: '담당자C' });
  assert.equal(w.ledger.at(3, c('입력자')), '담당자C');
  assert.equal(w.ctx.getFormData().user, '담당자C');
});

test('폼에 이름을 적었으면 이메일이 있어도 그 이름을 쓴다(입력창에서 물은 이름을 버리지 않는다)', () => {
  const w = world({ email: 'a@example.com' });
  w.ctx.saveEntry({ ...structuredClone(FORM), files: [], userName: '담당자C' });
  assert.equal(w.ledger.at(3, c('입력자')), '담당자C');
  w.ctx.saveEntry({ ...structuredClone(FORM), 금액: 90000, files: [], userName: '' }); // 다음부터는 기억한 이름
  assert.equal(w.ledger.at(4, c('입력자')), '담당자C');
});

test('증빙 정리: 남의 파일은 건너뛰고 기록, 짝 없는 파일은 _미등록으로', () => {
  const w = world();
  w.ctx.saveEntry(structuredClone(FORM)); // 2번 행 증빙
  const root = w.project.path(['증빙']);
  const mine = w.project.path(['증빙', '2_간접비', '01_회의비']).files[0];
  w.ledger.put(3, c('지급처'), '다라상사'); // 이름이 바뀌어야 함
  mine.locked = true; // 남의 파일
  const stray = root.createFile({ name: '모름.pdf' });
  const res = w.ctx.tidyEvidenceMenu();
  assert.deepEqual({ ...res }, { moved: 1, failed: 1 }); // vm 밖 객체로
  assert.equal(w.project.path(['증빙', '_미등록']).files[0], stray);
  const log = w.sheets.find((s) => s.name === '정리기록');
  assert.match(log.v.map((r) => r.join('|')).join('\n'), /주인 실행 필요 \(담당자B\)/);
});

test('점검: 점검결과 시트에 기록', () => {
  const w = world();
  const n = w.ctx.runChecksMenu();
  const sh = w.sheets.find((s) => s.name === '점검결과');
  assert.equal(sh.v[1].join('|'), '유형|연번|행|내용');
  assert.equal(sh.v.length, 2 + n);
  assert.ok(n >= 2); // 2행: 전표제출 없음·증빙 링크 없음
  assert.ok(sh.v.some((r) => r[0] === '증빙 링크 없음' && r[2] === 2), sh.v.map((r) => r.join('|')).join('\n'));
});

test('점검: 결과가 점검결과 시트 행보다 많으면 늘려서 적는다', () => {
  const w = world();
  w.sheets.push(Object.assign(new FSheet('점검결과'), { maxRows: 2 }));
  const n = w.ctx.runChecksMenu();
  const sh = w.sheets.find((s) => s.name === '점검결과');
  assert.equal(sh.v.length, 2 + n);
});

test('점검: 연번 없이 직접 적은 행도 몇 행인지 보인다', () => {
  const w = world();
  w.ledger.put(60, c('세세목'), '회의비');
  w.ledger.put(60, c('금액'), 10000);
  w.ctx.runChecksMenu();
  const sh = w.sheets.find((s) => s.name === '점검결과');
  const hit = sh.v.find((r) => r[0] === '증빙 링크 없음' && r[2] === 60);
  assert.ok(hit, sh.v.map((r) => r.join('|')).join('\n'));
  assert.equal(hit[1], ''); // 연번은 비어 있어도
});

test('처음 설정: 시트가 이미 있으면 만들지 않고 증빙 폴더·_구성 숨김만', () => {
  const w = world();
  const names = w.sheets.map((x) => x.name);
  w.ctx.setup();
  assert.ok(w.project.path(['증빙']));
  assert.deepEqual(w.sheets.map((x) => x.name), names); // 집행내역이 있으면 다시 만들지 않는다(PROJECT 없이도)
  assert.equal(w.sheets.find((x) => x.name === '_구성').hidden, true);
  w.ctx.setup(); // 두 번 해도 폴더 하나
  assert.equal(w.project.folders.filter((f) => f.name === '증빙').length, 1);
});

test('증빙 폴더를 열 수 없으면 새로 만들지 않고 안내', () => {
  const w = world();
  const before = w.props.doc.evidenceRootId;
  w.props.doc.evidenceRootId = 'folder-남의-것';
  assert.throws(() => w.ctx.saveEntry(structuredClone(FORM)), /증빙 폴더.*공유/);
  assert.equal(w.props.doc.evidenceRootId, 'folder-남의-것'); // 남의 내 드라이브로 바꾸지 않음
  assert.equal(w.drive.folders.filter((f) => f.name === '증빙').length, 0);
  assert.ok(before);
});

test('같은 폴더에 다른 사업의 증빙 폴더가 있어도 따로 만든다', () => {
  const w = world({ ready: false });
  const other = w.project.createFolder('증빙'); // 다른 사업비 시트가 먼저 만든 폴더
  w.ctx.setup();
  const id = w.props.doc.evidenceRootId;
  assert.ok(id);
  assert.notEqual(id, other.id);
  assert.equal(w.project.folders.length, 2);
  w.ctx.setup(); // 다시 눌러도 그 폴더 그대로
  assert.equal(w.props.doc.evidenceRootId, id);
  assert.equal(w.project.folders.length, 2);
});

test('증빙 올리기: 고른 행 연번으로 이름을 붙이고 비고에 링크', () => {
  const w = world();
  w.ledger.put(2, c('거래일'), '2026-03-15');
  const res = w.ctx.attachToRow(2, structuredClone(FORM.files));
  assert.equal(res.links[0].name, '0001_20260315_회의비_가나식당_1000000.pdf');
});

test('증빙 올리기: 직접 적어 연번이 빈 행은 연번을 새로 매긴 뒤 올린다(0000_ 없음)', () => {
  const w = world();
  w.ledger.put(6, c('세세목'), '회의비');
  w.ledger.put(6, c('금액'), 10000);
  w.ledger.put(6, c('거래일'), '2026-04-01');
  w.ledger.put(6, c('지급처'), '다라상회');
  const res = w.ctx.attachToRow(6, structuredClone(FORM.files).concat(structuredClone(FORM.files)));
  assert.equal(w.ledger.at(6, c('연번')), 2);
  assert.deepEqual(Array.from(res.links, (x) => x.name.slice(0, 5)), ['0002_', '0002_']); // 스크립트 쪽 배열이라 Array.from
  assert.equal(w.ctx.saveEntry({ ...structuredClone(FORM), files: [] }).연번, 3); // 매긴 번호는 다시 안 씀
});

test('증빙 올리기: 창을 연 뒤 행이 밀려도 처음 고른 집행 건에 올린다', () => {
  const w = world();
  w.ledger.put(2, c('거래일'), '2026-03-15');
  w.ledger.active = w.ledger.getRange(2, 1);
  w.ctx.attachEvidence();
  const key = decodeURIComponent(/data-key="([^"]*)"/.exec(w.state.sidebar.html)[1]);
  // 창이 열린 사이 누가 정렬해 고른 건은 6행으로, 2행엔 다른 건이 들어옴
  const row2 = COLS.map((_, i) => w.ledger.at(2, i + 1));
  row2.forEach((v, i) => w.ledger.put(6, i + 1, v));
  w.ledger.put(2, c('연번'), 9); w.ledger.put(2, c('지급처'), '마바식당'); w.ledger.put(2, c('금액'), 5000);
  const res = w.ctx.attachToRow(2, structuredClone(FORM.files), key);
  assert.equal(res.row, 6);
  assert.equal(res.links[0].name, '0001_20260315_회의비_가나식당_1000000.pdf');
  w.ledger.put(6, c('지급처'), '다른곳'); // 그 건이 아예 없으면 안내
  assert.throws(() => w.ctx.attachToRow(6, structuredClone(FORM.files), key), /다시 고른/);
});

test('증빙 올리기: 연번이 숫자가 아니면 안내', () => {
  const w = world();
  w.ledger.put(2, c('거래일'), '2026-03-15');
  w.ledger.put(2, c('연번'), '가');
  assert.throws(() => w.ctx.attachToRow(2, structuredClone(FORM.files)), /연번/);
});

test('처음 설정 전에는 증빙을 올리지 않고 안내', () => {
  const w = world({ ready: false });
  assert.throws(() => w.ctx.saveEntry(structuredClone(FORM)), /처음 설정/);
  assert.equal(w.project.path(['증빙']), undefined);
});

test('증빙 폴더가 휴지통에 있으면 안내', () => {
  const w = world();
  w.project.path(['증빙']).trashed = true;
  assert.throws(() => w.ctx.saveEntry(structuredClone(FORM)), /휴지통/);
});

test('증빙 정리: 정리기록이 시트 행 끝까지 찼어도 늘려서 남긴다', () => {
  const w = world();
  const log = Object.assign(new FSheet('정리기록', [['시각', '사람', '파일', '원래 위치', '새 위치', '결과']]), { maxRows: 1 });
  w.sheets.push(log);
  w.ctx.saveEntry(structuredClone(FORM));
  w.project.path(['증빙']).createFile({ name: '모름.pdf' });
  w.project.path(['증빙']).createFile({ name: '모름2.pdf' });
  const res = w.ctx.tidyEvidenceMenu();
  assert.equal(log.v.length, 1 + res.moved + res.failed);
  assert.ok(log.v.length >= 3);
});

test('증빙 정리도 잠금을 잡는다', () => {
  const w = world({ lockOk: false });
  assert.throws(() => w.ctx.tidyEvidenceMenu(), /다른 분이 저장 중입니다/);
});

test('행은 저장됐는데 증빙 올리기가 실패하면 행 번호와 함께 알려 다시 저장하지 않게 한다', () => {
  const w = world();
  w.ctx.Utilities.newBlob = () => { throw new Error('용량 초과'); };
  const res = w.ctx.saveEntry(structuredClone(FORM));
  assert.equal(res.row, 3);
  assert.match(res.uploadError, /용량 초과/);
  assert.equal(w.ledger.at(3, c('세세목')), '회의비');
  assert.equal(w.state.released, 1);
});

test('저장 직후 그 행이 다른 입력으로 바뀌면 알린다', () => {
  const w = world();
  w.ctx.SpreadsheetApp.flush = () => w.ledger.put(3, c('금액'), 999); // 사람이 같은 행에 Enter
  assert.throws(() => w.ctx.saveEntry({ ...structuredClone(FORM), files: [] }), /3행.*겹쳤습니다/);
});

test('=, +, - 로 시작하는 글은 수식이 아니라 글로 저장', () => {
  const w = world();
  w.ctx.saveEntry({ ...structuredClone(FORM), files: [], 내용: '=1+1 다과', 지급처: '-가나' });
  assert.equal(w.ledger.f[2][c('내용') - 1], '');
  assert.equal(w.ledger.at(3, c('내용')), "'=1+1 다과");
  assert.equal(w.ledger.at(3, c('지급처')), "'-가나");
});

test('Ctrl+K 로 건 증빙 링크도 링크로 본다', () => {
  const w = world();
  const f = w.project.path(['증빙']).createFile({ name: '0001_영수증.pdf' });
  w.ledger.put(2, c('비고'), '영수증');
  w.ledger.links = { [`2,${c('비고')}`]: `https://drive.google.com/file/d/${f.id}/view?usp=drive_link` };
  w.ctx.runChecksMenu();
  const sh = w.sheets.find((s) => s.name === '점검결과');
  assert.ok(!sh.v.some((r) => r[0] === '증빙 링크 없음' && r[2] === 2), sh.v.map((r) => r.join('|')).join('\n'));
});

// 둘째 파일부터 실패: 첫 파일만 만들어진 상태
const failSecond = (w) => { let n = 0; const orig = w.ctx.Utilities.newBlob; w.ctx.Utilities.newBlob = (...a) => { if (++n > 1) throw new Error('용량 초과'); return orig(...a); }; };
const TWO = () => structuredClone(FORM.files).concat(structuredClone(FORM.files));

test('저장: 증빙 여러 개 중 뒤 파일이 실패해도 앞에서 올린 파일은 링크하고 알린다', () => {
  const w = world();
  failSecond(w);
  const res = w.ctx.saveEntry({ ...structuredClone(FORM), files: TWO() });
  assert.equal(res.links.length, 1);
  assert.match(res.uploadError, /용량 초과/);
  assert.match(w.ledger.f[2][c('비고') - 1], new RegExp(res.links[0].id));
});

test('증빙 올리기: 뒤 파일이 실패해도 앞에서 올린 파일은 링크하고 알린다', () => {
  const w = world();
  w.ledger.put(2, c('거래일'), '2026-03-15');
  failSecond(w);
  const res = w.ctx.attachToRow(2, TWO());
  assert.equal(res.links.length, 1);
  assert.match(res.uploadError, /용량 초과/);
  assert.match(w.ledger.f[1][c('비고') - 1], new RegExp(res.links[0].id));
});

test('증빙 올리기: 연번을 새로 매기면 바뀐 건 표시(key)를 돌려줘 같은 창에서 또 올릴 수 있다', () => {
  const w = world();
  w.ledger.put(6, c('세세목'), '회의비');
  w.ledger.put(6, c('금액'), 10000);
  w.ledger.put(6, c('거래일'), '2026-04-01');
  w.ledger.active = w.ledger.getRange(6, 1);
  w.ctx.attachEvidence();
  const key = decodeURIComponent(/data-key="([^"]*)"/.exec(w.state.sidebar.html)[1]);
  const res = w.ctx.attachToRow(6, structuredClone(FORM.files), key);
  assert.equal(w.ledger.at(6, c('연번')), 2);
  assert.match(res.key, /^\["2","회의비"/); // 연번이 들어간 새 표시
  const again = w.ctx.attachToRow(res.row, structuredClone(FORM.files), res.key);
  assert.equal(again.links[0].name.slice(0, 5), '0002_');
});

test('증빙 올리기: 비고에 적어 둔 글은 링크로 덮지 않는다', () => {
  const w = world();
  w.ledger.put(2, c('거래일'), '2026-03-15');
  w.ledger.put(2, c('비고'), '현금 결제 예외');
  w.ctx.attachToRow(2, structuredClone(FORM.files));
  assert.equal(w.ledger.at(2, c('비고')), '현금 결제 예외');
  assert.equal(w.ledger.f[1][c('비고') - 1] || '', '');
});
