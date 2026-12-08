// ptp-budget 구글 시트판: 시트 메뉴 스크립트의 순수 로직(lib.js) 테스트.
// lib.js 는 Apps Script 용 전역 함수 파일이라 import/export 없이 vm 으로 읽는다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const LIB = new URL('../skills/ptp-budget/google/lib.js', import.meta.url);

export function loadLib(extra = {}) {
  const ctx = vm.createContext({ ...extra });
  vm.runInContext(fs.readFileSync(LIB, 'utf8'), ctx, { filename: 'lib.js' });
  return ctx;
}

const L = loadLib();
const plain = (x) => JSON.parse(JSON.stringify(x));

const CODES = [
  { 비목: '직접비', 세목: '운영', 세세목: '행사 대행', 예산: 50000000 },
  { 비목: '직접비', 세목: '운영', 세세목: '장소 임차', 예산: 10000000 },
  { 비목: '간접비', 세목: '경비', 세세목: '회의비', 예산: 2000000, 변경예산: 3000000 },
];

function rec(o) {
  return { _row: 2, _formulas: [], _link: null, ...o };
}

test('slug·payeeKey·safeFolder 는 파이썬 규칙과 같다', () => {
  assert.equal(L.slug('㈜가나식당'), '가나식당');
  assert.equal(L.slug('(주) 다라 / 상사'), '다라상사');
  assert.equal(L.slug('International Conference Services Ltd'), 'InternationalConfere');
  assert.equal(L.payeeKey('International Conference Services Ltd'), 'InternationalConferenceServicesLtd');
  assert.equal(L.slug('한빛-123 (유)'), '한빛123');
  assert.equal(L.slug(null), '');
  assert.equal(L.safeFolder('국내/여비'), '국내·여비');
  assert.equal(L.safeFolder('행사 : 대행*'), '행사 대행');
  assert.equal(L.safeFolder('  공백   많음 '), '공백 많음');
});

test('같은 지급처·금액·거래일 건 찾기(지급처 띄어쓰기 무시, 거래일이 빈 쪽은 같은 것으로)', () => {
  const rows = [rec({ _row: 2, 연번: 1, 지급처: '가나 식당', 금액: 84000, 거래일: '2026-03-12' }),
    rec({ _row: 3, 연번: 2, 지급처: '다라상회', 금액: 5000, 거래일: '' })];
  assert.equal(L.findDuplicate(rows, { 지급처: '가나식당', 금액: 84000, 거래일: '2026-03-12' })._row, 2);
  assert.equal(L.findDuplicate(rows, { 지급처: '가나식당', 금액: 84000, 거래일: '2026-03-13' }), null);
  assert.equal(L.findDuplicate(rows, { 지급처: '가나식당', 금액: 84001, 거래일: '2026-03-12' }), null);
  assert.equal(L.findDuplicate(rows, { 지급처: '다라 상회', 금액: 5000, 거래일: '2026-04-01' })._row, 3);
  assert.equal(L.findDuplicate(rows, { 지급처: '', 금액: 5000, 거래일: '2026-04-01' }), null);
});

test('비목·세세목 순번은 표 등장 순서(세세목은 비목마다 1부터)', () => {
  const cats = plain(L.buildCategories([...CODES, { 비목: '', 세세목: 'x' }, { 비목: '간접비', 세세목: '' }]));
  assert.deepEqual(cats.map((c) => [c.세세목, c.비목순번, c.세세목순번]),
    [['행사 대행', 1, 1], ['장소 임차', 1, 2], ['회의비', 2, 1]]);
  assert.deepEqual(plain(L.evidenceFolder(cats[2])), ['증빙', '2_간접비', '01_회의비']);
});

test('증빙 파일 이름', () => {
  assert.equal(L.evidenceName(12, '2026-03-15', '회의 식대 및 다과', '㈜가나식당', 84000, '.PDF'),
    '0012_20260315_회의식대및다과_가나식당_84000.pdf');
  assert.equal(L.evidenceName(12, '2026-03-15', '회의비', '가나식당', 84000, 'jpg', 2),
    '0012_20260315_회의비_가나식당_84000_2.jpg');
});

test('드라이브 링크 수식과 파일 ID', () => {
  assert.equal(L.linkFormula('abc_1-X', '영수증 "1".pdf'),
    '=HYPERLINK("https://drive.google.com/file/d/abc_1-X/view","영수증 ""1"".pdf")');
  assert.equal(L.driveId('=HYPERLINK("https://drive.google.com/file/d/abc_1-X/view","a")'), 'abc_1-X');
  assert.equal(L.driveId('https://drive.google.com/open?id=Q9z'), 'Q9z');
  assert.equal(L.driveId('./증빙/a.pdf'), null);
});

test('다음 연번 = 값 연번 최대 + 1', () => {
  assert.equal(L.nextSerial([]), 1);
  assert.equal(L.nextSerial([rec({ 연번: 3 }), rec({ 연번: '7' }), rec({ 연번: '가' }), rec({ 연번: null })]), 8);
});

test('빈 행 찾기: 자동 수식 열만 있는 행은 비었고, 링크만 있는 행은 찼다', () => {
  const cols = ['연번', '비목', '세세목', '금액', '비고'];
  const rows = [
    rec({ _row: 2, 연번: 1, 세세목: '회의비', 금액: 1000, _formulas: ['비목'] }),
    rec({ _row: 3, 연번: 2, _formulas: ['비목'], 비고: '', _link: { id: 'x' } }),
    rec({ _row: 4, 연번: 3, _formulas: ['비목'] }),
    rec({ _row: 5, 연번: 4, _formulas: ['비목'] }),
  ];
  const auto = plain(L.autoColumns(rows, cols, ['연번', '입력자']));
  assert.deepEqual(auto, ['연번', '비목']); // 아는 자동 열 + 모든 행에 수식인 열
  assert.equal(L.findFreeRow(rows, cols, auto, ['세세목', '금액']), 4);
  rows[3].비고 = '메모';
  assert.equal(L.findFreeRow(rows, cols, auto, ['세세목', '금액']), null); // 남은 빈 행 없음 → 표를 늘린다
});

test('잔액 미리보기: 변경예산 우선, 전표 미제출 건도 뺀다', () => {
  const cats = L.buildCategories(CODES);
  const rows = [
    rec({ 세세목: '회의비', 금액: 1000000, 전표제출: '2026-03-02' }),
    rec({ 세세목: '회의비', 금액: 500000 }),
    rec({ 세세목: '장소 임차', 금액: 7 }),
  ];
  assert.deepEqual(plain(L.balance(cats[2], rows, 2000000)), { budget: 3000000, entered: 1500000, after: -500000 });
});

test('점검: 유형별로 찾는다', () => {
  const cats = L.buildCategories(CODES);
  const files = [
    { id: 'f1', name: '0001_x.pdf', path: ['증빙', '2_간접비', '01_회의비'] },
    { id: 'f2', name: '0002_y.pdf', path: ['증빙', '2_간접비', '01_회의비'] },
    { id: 'f9', name: '아무거나.pdf', path: ['증빙'] },
    { id: 'f8', name: '옛것.pdf', path: ['증빙', '_미등록'] },
    { id: 'f1b', name: '0001_x_2.pdf', path: ['증빙', '2_간접비', '01_회의비'] },
  ];
  const rows = [
    rec({ 연번: 1, 세세목: '회의비', 금액: 2500000, 거래일: '2026-03-01', 전표제출: '2026-03-02', 지급처: '㈜가나', _link: { id: 'f1' } }),
    rec({ 연번: 2, 세세목: '회의비', 금액: 2500000, 거래일: '2026-03-01', 전표제출: '2026-03-05', 지급처: '가나', _link: { id: 'f2' } }),
    rec({ 연번: 3, 세세목: '없는것', 금액: '12,000원', 결재일: '2026-02-30', _link: { id: 'f2' } }),
    rec({ 연번: 4, 세세목: '', 금액: null, 지급처: '다라', _link: { id: 'gone' } }),
    rec({ 연번: 5, 세세목: '장소 임차', 금액: 10, 전표제출: '2026-04-01' }),
    rec({ 연번: 6, _formulas: ['비목'] }), // 빈 행: 점검하지 않음
  ];
  const got = plain(L.runChecks(rows, cats, files)).map((c) => `${c.유형}#${c.연번 ?? '-'}`).sort();
  assert.deepEqual(got, [
    '금액 오류#3', '금액 오류#4',
    '날짜 오류#3',
    '링크 중복#2', '링크 중복#3',
    '미등록 증빙#-',
    '세세목 미분류#3', '세세목 미분류#4',
    '예산 초과#-',
    '전표제출 없음#3', '전표제출 없음#4',
    '중복 의심#2',
    '증빙 누락#4',
    '증빙 링크 없음#5',
  ].sort());
});

test('점검: 재원구분 열이 있으면 빈 칸을 재원 미지정으로 알린다', () => {
  const cats = L.buildCategories(CODES);
  const base = { 세세목: '회의비', 금액: 1000, 전표제출: '2026-03-02', 지급처: '가나', _link: null };
  const rows = [rec({ ...base, 연번: 1, 재원구분: '국비' }), rec({ ...base, 연번: 2, 지급처: '다라', 재원구분: '' })];
  const got = plain(L.runChecks(rows, cats, [])).filter((c) => c.유형 === '재원 미지정').map((c) => c.연번);
  assert.deepEqual(got, [2]);
  const noCol = [rec({ ...base, 연번: 3 })]; // 재원 1가지 사업: 재원구분 열 없음
  assert.equal(plain(L.runChecks(noCol, cats, [])).filter((c) => c.유형 === '재원 미지정').length, 0);
});

test('증빙 정리 계획: 비고에 링크 없이 메모만 있어도 연번이 붙은 증빙은 정리한다', () => {
  const cats = L.buildCategories(CODES);
  const files = [
    { id: 'a2', name: '0003_20260301_회의비_옛곳_10_2.pdf', path: ['증빙', '1_직접비'] },
    { id: 'a1', name: '0003_20260301_회의비_옛곳_10.pdf', path: ['증빙', '1_직접비'] },
  ];
  // 지급처를 고친 행 — 비고는 '현금 결제 예외' 메모라 링크가 없다
  const rows = [rec({ 연번: 3, 세세목: '회의비', 금액: 10, 거래일: '2026-03-01', 지급처: '새곳', 비고: '현금 결제 예외', _link: null })];
  const p = plain(L.planTidy(rows, cats, files));
  assert.deepEqual(p.moves, [
    { fileId: 'a1', folder: ['증빙', '2_간접비', '01_회의비'], name: '0003_20260301_회의비_새곳_10.pdf' },
    { fileId: 'a2', folder: ['증빙', '2_간접비', '01_회의비'], name: '0003_20260301_회의비_새곳_10_2.pdf' },
  ]);
  assert.deepEqual(p.orphans, []);
});

test('증빙 정리 계획: 붙임 10개 이상도 이미 맞으면 옮기지 않음(_10 이 _2 앞에 오지 않게)', () => {
  const cats = L.buildCategories(CODES);
  const folder = ['증빙', '2_간접비', '01_회의비'];
  const base = '0003_20260301_회의비_가나_10';
  const files = [{ id: 'm', name: base + '.pdf', path: folder }];
  for (let i = 2; i <= 11; i++) files.push({ id: 'x' + i, name: base + '_' + i + '.pdf', path: folder });
  const rows = [rec({ 연번: 3, 세세목: '회의비', 금액: 10, 거래일: '2026-03-01', 지급처: '가나', _link: { id: 'm' } })];
  assert.deepEqual(plain(L.planTidy(rows, cats, files)).moves, []);
});

test('증빙 정리 계획: 이름·폴더가 다르면 옮기고, 짝 없는 파일은 _미등록으로', () => {
  const cats = L.buildCategories(CODES);
  const files = [
    { id: 'f1', name: '옛이름.pdf', path: ['증빙'] },
    { id: 'f1b', name: '0001_옛_2.PDF', path: ['증빙'] },
    { id: 'ok', name: '0002_20260301_장소임차_다라_10.pdf', path: ['증빙', '1_직접비', '02_장소 임차'] },
    { id: 'orph', name: '모름.pdf', path: ['증빙', '1_직접비'] },
    { id: 'keep', name: '옛것.pdf', path: ['증빙', '_미등록'] },
  ];
  const rows = [
    rec({ 연번: 1, 세세목: '회의비', 금액: 84000, 거래일: '2026-03-15', 지급처: '㈜가나식당', _link: { id: 'f1' } }),
    rec({ 연번: 2, 세세목: '장소 임차', 금액: 10, 거래일: '2026-03-01', 지급처: '다라', _link: { id: 'ok' } }),
  ];
  const p = plain(L.planTidy(rows, cats, files));
  assert.deepEqual(p.moves, [
    { fileId: 'f1', folder: ['증빙', '2_간접비', '01_회의비'], name: '0001_20260315_회의비_가나식당_84000.pdf' },
    { fileId: 'f1b', folder: ['증빙', '2_간접비', '01_회의비'], name: '0001_20260315_회의비_가나식당_84000_2.pdf' },
  ]);
  assert.deepEqual(p.orphans, ['orph']);
});

// ---------- 예산변경 이력 ----------
const LINES = [
  { 비목: '직접비', 세세목: '행사 대행', 예산: 50000000, 변경예산: 45000000, row: 8 },
  { 비목: '직접비', 세세목: '장소 임차', 예산: 10000000, 변경예산: 15000000, row: 9 },
  { 비목: '간접비', 세세목: '회의비', 예산: 2000000, 변경예산: null, row: 12 },
];
const of = (hist, n) => hist.filter((h) => h.차수 === n);

test('예산변경 요청: 0차 당초 + 1차 요청, 승인 전 다시 요청하면 같은 차수', () => {
  const r = L.changeRequest([], LINES, '2026-12-08', '행사 축소');
  assert.equal(r.차수, 1);
  assert.equal(of(r.hist, 0).length, 3);
  assert.deepEqual(plain(of(r.hist, 1).map((h) => [h.세세목, h.상태, h['변경 전'], h['변경 후'], h.증감, h.사유])), [
    ['행사 대행', '요청', 50000000, 45000000, -5000000, '행사 축소'],
    ['장소 임차', '요청', 10000000, 15000000, 5000000, '행사 축소'],
  ]);
  const again = [{ ...LINES[0], 변경예산: 44000000 }, { ...LINES[1], 변경예산: null }, LINES[2]];
  const r2 = L.changeRequest(r.hist, again, '2026-12-09', '다시');
  assert.equal(r2.차수, 1);
  assert.deepEqual(plain(of(r2.hist, 1).map((h) => [h.세세목, h['변경 후']])), [['행사 대행', 44000000]]);
  assert.equal(of(r2.hist, 0).length, 3);
  assert.throws(() => L.changeRequest([], LINES.map((x) => ({ ...x, 변경예산: null })), '2026-12-08', ''), /바뀌는/);
});

test('예산변경 승인 계획: 요청과 (안) 이 같아야 함, 총액 계산', () => {
  const r = L.changeRequest([], LINES, '2026-12-08', '');
  const p = L.changeApprove(r.hist, LINES);
  assert.deepEqual(plain(p), { 차수: 1, asked: { '행사 대행': 45000000, '장소 임차': 15000000 },
    base: { '행사 대행': 50000000, '장소 임차': 10000000 }, before: 62000000, after: 62000000 });
  assert.throws(() => L.changeApprove(r.hist, [{ ...LINES[0], 변경예산: 44000000 }, LINES[1], LINES[2]]), /다시 요청/);
  assert.throws(() => L.changeApprove([], LINES), /요청/);
  const done = L.markChange(r.hist, 1, { 상태: '승인', 승인일: '2026-12-20', 문서번호: 'OO과-123' });
  assert.ok(of(done, 1).every((h) => h.상태 === '승인' && h.승인일 === '2026-12-20'));
  const after = [{ ...LINES[0], 예산: 45000000, 변경예산: 40000000 }, { ...LINES[1], 예산: 15000000, 변경예산: 20000000 }, LINES[2]];
  const r3 = L.changeRequest(done, after, '2026-12-21', '');
  assert.equal(r3.차수, 2);
  assert.equal(of(r3.hist, 2)[0]['변경 전'], 45000000);
});

test('예산변경 반려: 상태·사유, 다음 요청은 새 차수', () => {
  const r = L.changeRequest([], LINES, '2026-12-08', '행사 축소');
  const j = L.changeReject(r.hist, '전담기관 반려');
  assert.equal(j.차수, 1);
  assert.deepEqual(plain(j.names), ['행사 대행', '장소 임차']);
  assert.ok(of(j.hist, 1).every((h) => h.상태 === '반려' && h.사유 === '행사 축소 / 반려: 전담기관 반려'));
  assert.equal(L.changeRequest(j.hist, LINES, '2026-12-09', '').차수, 2);
  assert.throws(() => L.changeReject(j.hist, ''), /요청/);
});

test('예산변경 재원: 사업비 문구 읽기·쓰기, 총액이 바뀌면 재원 금액 필요', () => {
  const t = '       - 사업비 : (국비) 60백만원, (시비) 40백만원';
  assert.deepEqual(plain(L.fundsFromText(t)), { 국비: 60000000, 시비: 40000000 });
  assert.equal(L.fundText(t, { 국비: 65000000, 시비: 40000000 }, 105000000), '       - 사업비 : (국비) 65백만원, (시비) 40백만원');
  assert.equal(L.fundText('       - 사업비 : 100백만원', {}, 101500000), '       - 사업비 : 101,500,000원');
  const f = { 국비: 60000000, 시비: 40000000 };
  assert.equal(L.planFunds(f, 100000000, 100000000, null), null);
  assert.throws(() => L.planFunds(f, 100000000, 105000000, null), /재원/);
  assert.throws(() => L.planFunds(f, 100000000, 105000000, { 국비: 60000000, 시비: 40000000 }), /합/);
  assert.throws(() => L.planFunds(f, 100000000, 105000000, { 국비: 65000000, 도비: 40000000 }), /재원/);
  assert.deepEqual(plain(L.planFunds(f, 100000000, 105000000, { 국비: 65000000, 시비: 40000000 })), { 국비: 65000000, 시비: 40000000 });
  assert.deepEqual(plain(L.planFunds({ 국비: 100000000 }, 100000000, 105000000, null)), { 국비: 105000000 });
});

test('예산변경 (안) 값은 0 이상 원 단위 정수, 재원 이름에 괄호가 있어도 읽음', () => {
  for (const bad of [-500, 1500.5]) {
    assert.throws(() => L.changeRequest([], [LINES[0], LINES[1], { ...LINES[2], 변경예산: bad }], '2026-12-08', ''), /회의비/);
  }
  const t = '       - 사업비 : (국비(산업부)) 60백만원, (시비) 40백만원';
  assert.deepEqual(plain(L.fundsFromText(t)), { '국비(산업부)': 60000000, 시비: 40000000 });
  assert.equal(L.fundText(t, { '국비(산업부)': 65000000, 시비: 40000000 }, 105000000), '       - 사업비 : (국비(산업부)) 65백만원, (시비) 40백만원');
});

test('예산변경 이력 표 ↔ 줄', () => {
  const r = L.changeRequest([], LINES, '2026-12-08', '');
  const grid = L.historyGrid(r.hist);
  assert.deepEqual(plain(grid[0]), plain(L.CHANGE_HEAD));
  assert.deepEqual(plain(L.readHistory(grid)), plain(r.hist));
});
