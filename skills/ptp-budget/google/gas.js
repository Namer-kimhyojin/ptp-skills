// ptp-budget 시트 메뉴: 구글 호출(시트·드라이브·잠금). lib.js 의 함수를 쓴다. Apps Script 전역 함수 파일.
// 시트 구성(create --google 이 만든다):
//   집행내역 1행 = 머리글(연번·비목·세목·세세목·금액·내용·거래일·전표제출·결재일·지급방법·지급처·재원구분·비고·입력자·입력시각)
//   _구성(숨김) 1행 = 머리글, 2행부터 [비목, 세목, 세세목, 예산, 변경예산, , 지급방법 목록, 재원 목록]

var LEDGER = '집행내역';
var CONFIG = '_구성';
var SUMMARY = '요약';
var CHECKS = '점검결과';
var TIDY_LOG = '정리기록';
var ROOT_KEY = 'evidenceRootId';
var NAME_KEY = 'userName';
var MAX_BYTES = 50 * 1024 * 1024;
var KNOWN_AUTO = ['연번', '비목', '세목', '입력자', '입력시각'];
var WRITE_COLS = ['연번', '세세목', '금액', '거래일', '내용', '지급처', '지급방법', '재원구분', '입력자', '입력시각'];
var LOCK_MSG = '다른 분이 저장 중입니다. 잠시 후 다시 눌러 주세요';

function onOpen() {
  SpreadsheetApp.getUi().createMenu('사업비')
    .addItem('처음 설정', 'setup')
    .addItem('집행 건 입력', 'showEntryForm')
    .addItem('증빙 올리기(선택한 행)', 'attachEvidence')
    .addItem('점검', 'runChecksMenu')
    .addItem('증빙 정리', 'tidyEvidenceMenu')
    .addToUi();
}

// ---------- 공통 ----------

function ss_() {
  return SpreadsheetApp.getActiveSpreadsheet();
}

function tz_() {
  return ss_().getSpreadsheetTimeZone() || 'Asia/Seoul';
}

function cell_(v) {
  if (Object.prototype.toString.call(v) === '[object Date]') return Utilities.formatDate(v, tz_(), 'yyyy-MM-dd');
  return v;
}

/** 집행내역 → {sheet, cols, rows(lib 형식)} */
function readLedger_() {
  var sh = ss_().getSheetByName(LEDGER);
  if (!sh) throw new Error("'" + LEDGER + "' 시트가 없습니다");
  var last = Math.max(sh.getLastRow(), 1);
  var width = sh.getLastColumn();
  var cols = sh.getRange(1, 1, 1, width).getValues()[0].map(String);
  var rows = [];
  if (last >= 2) {
    var vals = sh.getRange(2, 1, last - 1, width).getValues();
    var fmls = sh.getRange(2, 1, last - 1, width).getFormulas();
    vals.forEach(function (line, i) {
      var r = { _row: i + 2, _formulas: [], _link: null };
      cols.forEach(function (c, j) {
        if (!c) return;
        r[c] = cell_(line[j]);
        if (fmls[i][j]) r._formulas.push(c);
      });
      var bi = cols.indexOf('비고');
      if (bi >= 0) {
        var id = driveId(fmls[i][bi]) || driveId(line[bi]);
        if (id) r._link = { id: id };
      }
      rows.push(r);
    });
  }
  return { sheet: sh, cols: cols, rows: rows };
}

function readConfig_() {
  var sh = ss_().getSheetByName(CONFIG);
  if (!sh) throw new Error("'" + CONFIG + "' 시트가 없습니다. 이 스킬로 만든 구글용 파일인지 확인하세요");
  var last = sh.getLastRow();
  var vals = last >= 2 ? sh.getRange(2, 1, last - 1, 8).getValues() : [];
  var cats = buildCategories(vals.map(function (v) {
    return { 비목: v[0], 세목: v[1], 세세목: v[2], 예산: v[3], 변경예산: v[4] === '' ? null : v[4] };
  }));
  function list(j) { return vals.map(function (v) { return v[j]; }).filter(function (x) { return !blank(x); }).map(String); }
  return { cats: cats, payMethods: list(6), funds: list(7) };
}

function root_() {
  var id = PropertiesService.getDocumentProperties().getProperty(ROOT_KEY);
  if (id) {
    try { return DriveApp.getFolderById(id); } catch (e) { /* 지워졌으면 다시 만든다 */ }
  }
  return makeRoot_();
}

function makeRoot_() {
  var file = DriveApp.getFileById(ss_().getId());
  var parents = file.getParents();
  var parent = parents.hasNext() ? parents.next() : DriveApp.getRootFolder();
  var it = parent.getFoldersByName(EVIDENCE_ROOT);
  var folder = it.hasNext() ? it.next() : parent.createFolder(EVIDENCE_ROOT);
  PropertiesService.getDocumentProperties().setProperty(ROOT_KEY, folder.getId());
  return folder;
}

/** names = 증빙 아래 폴더 이름들(루트 '증빙' 제외) */
function ensureFolder_(root, names) {
  var cur = root;
  names.forEach(function (n) {
    var it = cur.getFoldersByName(n);
    cur = it.hasNext() ? it.next() : cur.createFolder(n);
  });
  return cur;
}

function listFiles_(folder, path, out) {
  var fs = folder.getFiles();
  while (fs.hasNext()) {
    var f = fs.next();
    out.push({ id: f.getId(), name: f.getName(), path: path.slice(), trashed: f.isTrashed(), file: f });
  }
  var ds = folder.getFolders();
  while (ds.hasNext()) {
    var d = ds.next();
    listFiles_(d, path.concat([d.getName()]), out);
  }
  return out;
}

function user_(name) {
  var email = '';
  try { email = Session.getActiveUser().getEmail(); } catch (e) { email = ''; }
  var props = PropertiesService.getUserProperties();
  if (name) props.setProperty(NAME_KEY, name);
  return email || props.getProperty(NAME_KEY) || '';
}

function writeSheet_(name, rows) {
  var sh = ss_().getSheetByName(name) || ss_().insertSheet(name);
  sh.clearContents();
  var w = Math.max.apply(null, rows.map(function (r) { return r.length; }));
  var grid = rows.map(function (r) { var x = r.slice(); while (x.length < w) x.push(''); return x; });
  sh.getRange(1, 1, grid.length, w).setValues(grid);
  return sh;
}

function now_() {
  return Utilities.formatDate(new Date(), tz_(), 'yyyy-MM-dd HH:mm');
}

// ---------- 메뉴 ----------

function setup() {
  var ss = ss_();
  ss.setSpreadsheetTimeZone('Asia/Seoul');
  var root = root_();
  user_();
  var cfg = ss.getSheetByName(CONFIG);
  if (cfg) cfg.hideSheet(); // 메뉴가 읽는 표 — 사람이 고칠 일 없음
  var sum = ss.getSheetByName(SUMMARY);
  if (sum) {
    ss.setActiveSheet(sum);
    ss.moveActiveSheet(1);
    // 비목 줄(8행부터 빈 줄 전까지) 막대 = 집행률
    for (var r = 8; String(sum.getRange(r, 1).getValues()[0][0] || '') !== ''; r++) {
      sum.getRange(r, 6).setFormula('=SPARKLINE(E' + r + ',{"charttype","bar";"max",1})');
    }
  }
  SpreadsheetApp.getUi().alert('설정 완료: 증빙 폴더 = ' + root.getName() + '\n증빙 폴더는 담당자·팀장에게만 공유하세요(링크 공개 금지).');
}

function showEntryForm() {
  SpreadsheetApp.getUi().showSidebar(HtmlService.createHtmlOutput(SIDEBAR_HTML).setTitle('집행 건 입력'));
}

function attachEvidence() {
  var sh = ss_().getActiveSheet();
  var row = sh.getActiveRange() ? sh.getActiveRange().getRow() : 0;
  if (sh.getName() !== LEDGER || row < 2) {
    SpreadsheetApp.getUi().alert("'" + LEDGER + "' 시트에서 증빙을 붙일 행을 먼저 선택하세요");
    return;
  }
  var html = HtmlService.createHtmlOutput(SIDEBAR_HTML.replace('data-mode="entry"', 'data-mode="attach" data-row="' + row + '"'))
    .setTitle('증빙 올리기 (' + row + '행)');
  SpreadsheetApp.getUi().showSidebar(html);
}

/** 사이드바가 처음 부를 때: 세세목·지급방법·재원 목록, 입력자 */
function getFormData() {
  var c = readConfig_();
  var u = user_();
  return { cats: c.cats, payMethods: c.payMethods, funds: c.funds, user: u, needName: !u };
}

function previewBalance(세세목, amount) {
  var c = readConfig_();
  var cat = c.cats.filter(function (x) { return x.세세목 === 세세목; })[0];
  if (!cat) return null;
  return balance(cat, readLedger_().rows, amount);
}

function checkFiles_(files) {
  (files || []).forEach(function (f) {
    var bytes = Math.floor(String(f.data || '').length * 3 / 4);
    if (bytes > MAX_BYTES) throw new Error("'" + f.name + "' 파일이 50MB 를 넘습니다. 나눠서 올려 주세요");
  });
}

function upload_(folder, files, serial, form, startSeq) {
  return (files || []).map(function (f, i) {
    var name = evidenceName(serial, form.거래일, form.세세목, form.지급처, form.금액, extOf(f.name), startSeq + i);
    var blob = Utilities.newBlob(Utilities.base64Decode(f.data), f.mimeType || 'application/octet-stream', name);
    var file = folder.createFile(blob);
    return { id: file.getId(), name: name };
  });
}

/**
 * 폼 저장. form = {세세목, 거래일 'YYYY-MM-DD', 지급처, 금액, 내용, 지급방법, 재원구분, files:[{name,mimeType,data(base64)}], force, userName}
 * 잔액이 모자라고 force 가 아니면 저장하지 않고 {needConfirm, balance} 를 돌려준다.
 */
function saveEntry(form) {
  var conf = readConfig_();
  var cat = conf.cats.filter(function (x) { return x.세세목 === form.세세목; })[0];
  if (!cat) throw new Error("세세목 '" + form.세세목 + "' 이(가) 비목표에 없습니다");
  if (!isNum(form.금액) || form.금액 <= 0) throw new Error('금액은 0보다 큰 숫자로 적어 주세요');
  if (!isoDate(form.거래일)) throw new Error('거래일을 날짜(예: 2026-03-15)로 적어 주세요');
  checkFiles_(form.files);
  if (!form.force) {
    var b = balance(cat, readLedger_().rows, form.금액);
    if (b.after < 0) return { needConfirm: true, balance: b };
  }
  var lock = LockService.getDocumentLock();
  if (!lock.tryLock(30000)) throw new Error(LOCK_MSG);
  try {
    var L = readLedger_(); // 잠금 안에서 다시 읽는다: 그 사이 다른 사람이 쓴 행·연번 반영
    var auto = autoColumns(L.rows, L.cols, KNOWN_AUTO);
    // 연번·입력자 등 자동 열은 빈 행에도 수식(ROW()-1 등)이 있을 수 있어 빈 행 판정·연번 계산에서 뺀다
    var mine = WRITE_COLS.filter(function (c) { return KNOWN_AUTO.indexOf(c) < 0; });
    var row = findFreeRow(L.rows, L.cols, auto, mine);
    if (row === null) row = (L.rows.length ? L.rows[L.rows.length - 1]._row : 1) + 1;
    var serial = nextSerial(L.rows.filter(hasData));
    var who = user_(form.userName);
    var values = { 연번: serial, 세세목: form.세세목, 금액: form.금액, 거래일: form.거래일, 내용: form.내용 || '',
      지급처: form.지급처 || '', 지급방법: form.지급방법 || '', 재원구분: form.재원구분 || '', 입력자: who, 입력시각: now_() };
    WRITE_COLS.forEach(function (c) {
      var j = L.cols.indexOf(c);
      if (j >= 0 && !(c === '재원구분' && !values[c])) L.sheet.getRange(row, j + 1).setValue(values[c]);
    });
    var links = [];
    if (form.files && form.files.length) {
      var folder = ensureFolder_(root_(), evidenceFolder(cat).slice(1));
      links = upload_(folder, form.files, serial, form, 1);
      var bi = L.cols.indexOf('비고');
      if (bi >= 0) L.sheet.getRange(row, bi + 1).setFormula(linkFormula(links[0].id, links[0].name));
    }
    SpreadsheetApp.flush();
    return { row: row, 연번: serial, links: links };
  } finally {
    lock.releaseLock();
  }
}

/** 이미 있는 행에 증빙 추가(교체하지 않음). 비고가 비었으면 첫 파일을 링크한다. */
function attachToRow(row, files) {
  checkFiles_(files);
  var lock = LockService.getDocumentLock();
  if (!lock.tryLock(30000)) throw new Error(LOCK_MSG);
  try {
    var L = readLedger_();
    var r = L.rows.filter(function (x) { return x._row === row; })[0];
    var cat = r && readConfig_().cats.filter(function (x) { return x.세세목 === r.세세목; })[0];
    if (!r || !cat || !isNum(Number(r.연번)) || !isoDate(r.거래일 || r.전표제출) || !isNum(r.금액)) {
      throw new Error(row + '행: 연번·세세목·거래일·금액을 먼저 채워 주세요');
    }
    var folder = ensureFolder_(root_(), evidenceFolder(cat).slice(1));
    var prefix = pad(Number(r.연번), 4) + '_';
    var have = 0, it = folder.getFiles();
    while (it.hasNext()) { if (it.next().getName().indexOf(prefix) === 0) have++; }
    var form = { 거래일: r.거래일 || r.전표제출, 세세목: r.세세목, 지급처: r.지급처, 금액: r.금액 };
    var links = upload_(folder, files, Number(r.연번), form, have + 1);
    var bi = L.cols.indexOf('비고');
    if (bi >= 0 && !r._link && links.length) L.sheet.getRange(row, bi + 1).setFormula(linkFormula(links[0].id, links[0].name));
    return { row: row, links: links };
  } finally {
    lock.releaseLock();
  }
}

function runChecksMenu() {
  var L = readLedger_();
  var cats = readConfig_().cats;
  var files = listFiles_(root_(), [EVIDENCE_ROOT], []);
  var res = runChecks(L.rows, cats, files);
  var rows = [['기준 ' + now_(), '점검 ' + res.length + '건'], ['유형', '연번', '내용']];
  res.forEach(function (c) { rows.push([c.유형, c.연번 === null ? '' : c.연번, c.내용]); });
  if (!res.length) rows.push(['문제 없음']);
  writeSheet_(CHECKS, rows);
  return res.length;
}

function logTidy_(entries) {
  if (!entries.length) return;
  var sh = ss_().getSheetByName(TIDY_LOG) || ss_().insertSheet(TIDY_LOG);
  if (sh.getLastRow() === 0) sh.getRange(1, 1, 1, 6).setValues([['시각', '사람', '파일', '원래 위치', '새 위치', '결과']]);
  sh.getRange(sh.getLastRow() + 1, 1, entries.length, 6).setValues(entries);
}

/** 계획대로 옮기고 이름을 바꾼다. 남의 파일 등으로 실패하면 건너뛰고 기록만(삭제 없음). */
function tidyEvidenceMenu() {
  var L = readLedger_();
  var cats = readConfig_().cats;
  var root = root_();
  var files = listFiles_(root, [EVIDENCE_ROOT], []);
  var byId = {};
  files.forEach(function (f) { byId[f.id] = f; });
  var plan = planTidy(L.rows, cats, files);
  var who = user_(), t = now_(), log = [], ok = 0, fail = 0;
  function apply(f, folderNames, name) {
    var from = f.path.concat([f.name]).join('/');
    var to = folderNames.concat([name]).join('/');
    try {
      f.file.moveTo(ensureFolder_(root, folderNames.slice(1)));
      if (f.name !== name) f.file.setName(name);
      ok++;
      log.push([t, who, name, from, to, '옮김']);
    } catch (e) {
      fail++;
      var owner = '';
      try { owner = f.file.getOwner() ? f.file.getOwner().getEmail() : ''; } catch (e2) { owner = ''; }
      log.push([t, who, f.name, from, to, '주인 실행 필요' + (owner ? ' (' + owner + ')' : '')]);
    }
  }
  plan.moves.forEach(function (m) { apply(byId[m.fileId], m.folder, m.name); });
  plan.orphans.forEach(function (id) { apply(byId[id], [EVIDENCE_ROOT, UNREGISTERED], byId[id].name); });
  logTidy_(log);
  return { moved: ok, failed: fail };
}
