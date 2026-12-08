// ptp-budget 시트 메뉴: 구글 호출(시트·드라이브·잠금). lib.js·sheets.js 의 함수를 쓴다. Apps Script 전역 함수 파일.
// 시트 구성('처음 설정'이 빈 스프레드시트에 sheets.js 계획대로 만든다, 사업 정보 = PROJECT):
//   집행내역 1행 = 머리글(연번·비목·세목·세세목·금액·내용·거래일·전표제출·결재일·지급방법·지급처·재원구분·비고·입력자·입력시각)
//   _구성(숨김) 1행 = 머리글, 2행부터 [비목, 세목, 세세목, 예산, 변경예산, , 지급방법 목록, 재원 목록]

var LEDGER = '집행내역';
var CONFIG = '_구성';
var SUMMARY = '요약';
var CHECKS = '점검결과';
var TIDY_LOG = '정리기록';
var ROOT_KEY = 'evidenceRootId';
var NAME_KEY = 'userName';
var SERIAL_KEY = 'serialHigh';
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
    .addSeparator()
    .addItem('예산변경 요청 기록', 'requestChangeMenu')
    .addItem('예산변경 승인 반영', 'approveChangeMenu')
    .addItem('예산변경 반려', 'rejectChangeMenu')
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
    var bi = cols.indexOf('비고');
    // Ctrl+K 로 건 링크는 수식이 없고 칸에 제목만 보인다 → 서식 있는 글의 링크 주소도 읽는다
    var rich = bi >= 0 ? sh.getRange(2, bi + 1, last - 1, 1).getRichTextValues() : [];
    vals.forEach(function (line, i) {
      var r = { _row: i + 2, _formulas: [], _link: null };
      cols.forEach(function (c, j) {
        if (!c) return;
        r[c] = cell_(line[j]);
        if (fmls[i][j]) r._formulas.push(c);
      });
      if (bi >= 0) {
        var url = rich[i] && rich[i][0] ? rich[i][0].getLinkUrl() : null;
        var id = driveId(fmls[i][bi]) || driveId(url) || driveId(line[bi]);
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

/**
 * 증빙 폴더. 처음 설정(create=true)에서만 새로 만든다.
 * 못 열면(공유 안 됨·일시 오류) 새로 만들지 않는다 — 남의 내 드라이브에 따로 생겨 증빙이 둘로 갈라지므로.
 */
function root_(create) {
  var id = PropertiesService.getDocumentProperties().getProperty(ROOT_KEY);
  if (!id) {
    if (create) return makeRoot_();
    throw new Error("먼저 '사업비 > 처음 설정'을 실행해 증빙 폴더를 만드세요");
  }
  var folder;
  try { folder = DriveApp.getFolderById(id); } catch (e) {
    throw new Error('증빙 폴더를 열 수 없습니다. 대표 담당자에게 증빙 폴더 공유(편집자)를 요청하세요');
  }
  if (folder.isTrashed()) throw new Error("증빙 폴더가 휴지통에 있습니다. 드라이브 휴지통에서 '" + folder.getName() + "' 폴더를 복원하세요");
  return folder;
}

function makeRoot_() {
  var file = DriveApp.getFileById(ss_().getId());
  var parents = file.getParents();
  var parent = parents.hasNext() ? parents.next() : DriveApp.getRootFolder();
  // 같은 폴더에 다른 사업비 시트의 '증빙'이 있어도 빌려 쓰지 않는다(증빙 정리가 남의 증빙을 옮기게 됨) → 이 시트 전용으로 새로
  var name = parent.getFoldersByName(EVIDENCE_ROOT).hasNext() ? EVIDENCE_ROOT + ' (' + file.getName() + ')' : EVIDENCE_ROOT;
  var folder = parent.createFolder(name);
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
  return props.getProperty(NAME_KEY) || email || ''; // 입력창에 적은 이름이 먼저(개인 계정은 이메일이 비기도 한다)
}

/** last 행까지 쓸 수 있게 시트 행을 늘린다(격자 밖 범위는 오류) */
function ensureRows_(sh, last) {
  var max = sh.getMaxRows();
  if (last > max) sh.insertRowsAfter(max, last - max);
}

function writeSheet_(name, rows) {
  var sh = ss_().getSheetByName(name) || ss_().insertSheet(name);
  sh.clearContents();
  var w = Math.max.apply(null, rows.map(function (r) { return r.length; }));
  var grid = rows.map(function (r) { var x = r.slice(); while (x.length < w) x.push(''); return x; });
  ensureRows_(sh, grid.length); // 결과가 시트 행보다 많으면 늘린다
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
  var lock = LockService.getDocumentLock();
  if (!lock.tryLock(30000)) throw new Error(LOCK_MSG);
  var root;
  try {
    // 이미 다 만든 시트는 다시 눌러도 건드리지 않는다. 만들다 멈췄으면(BUILD_KEY = started) 마저 만든다
    var building = PropertiesService.getDocumentProperties().getProperty(BUILD_KEY) === 'started';
    if (!ss.getSheetByName(LEDGER) || building) build_();
    root = root_(true);
  } finally { lock.releaseLock(); }
  user_();
  var cfg = ss.getSheetByName(CONFIG);
  if (cfg) cfg.hideSheet(); // 메뉴가 읽는 표 — 사람이 고칠 일 없음
  SpreadsheetApp.getUi().alert('설정 완료: 증빙 폴더 = ' + root.getName() + '\n증빙 폴더는 담당자·팀장에게만 공유하세요(링크 공개 금지).');
}

/** 계획 칸 값 → setValues 값: 수식은 그대로, 수식으로 읽힐 글은 글로 */
function planValue_(v) {
  if (v && typeof v === 'object') return v.f;
  return v === undefined || v === null ? '' : text_(v);
}

var BUILD_KEY = 'ptpBuild';

/** 빈 스프레드시트에 시트를 만든다(PROJECT = 스킬이 스크립트에 넣은 사업 정보) */
function build_() {
  if (typeof PROJECT === 'undefined') {
    throw new Error('이 스크립트에는 사업 정보가 없습니다. 스킬에서 만든 사업비메뉴.gs 를 붙여넣으세요(init_workbook.py google)');
  }
  var ss = ss_();
  var props = PropertiesService.getDocumentProperties();
  props.setProperty(BUILD_KEY, 'started');
  var specs = sheetPlan(PROJECT);
  // 시트를 먼저 다 만든다: 집행내역 세세목 목록이 뒤에 오는 _구성을 가리킨다(없으면 '범위를 찾을 수 없습니다')
  specs.forEach(function (s) { if (!ss.getSheetByName(s.name)) ss.insertSheet(s.name); });
  specs.forEach(function (s) {
    var sh = ss.getSheetByName(s.name);
    var w = Math.max.apply(null, s.rows.map(function (r) { return r.length; }).concat([1]));
    var grid = s.rows.map(function (r) {
      var line = [];
      for (var j = 0; j < w; j++) line.push(planValue_(r[j]));
      return line;
    });
    sh.getRange(1, 1, grid.length, w).setValues(grid);
    s.formats.forEach(function (f) { sh.getRange(f[0]).setNumberFormat(f[1]); });
    s.merges.forEach(function (a) { sh.getRange(a).merge(); });
    s.bold.forEach(function (a) { sh.getRange(a).setFontWeight('bold'); });
    if (s.freeze) sh.setFrozenRows(s.freeze);
    s.validations.forEach(function (v) {
      var b = SpreadsheetApp.newDataValidation();
      if (v.list) b = b.requireValueInList(v.list, true);
      else if (v.ref) b = b.requireValueInRange(ss.getRange(v.ref), true);
      else if (v.date) b = b.requireDate();
      else if (v.positive) b = b.requireNumberGreaterThan(0);
      sh.getRange(v.range).setDataValidation(b.setAllowInvalid(!!v.allowInvalid).build());
    });
    s.warn.forEach(function (a) { sh.getRange(a).protect().setWarningOnly(true); });
    if (s.red.length) { // 계획의 규칙으로 바꿔 둔다(다시 만들어도 겹치지 않게)
      sh.setConditionalFormatRules(s.red.map(function (x) {
        var rule = SpreadsheetApp.newConditionalFormatRule().whenFormulaSatisfied(x.formula).setFontColor(THEME.bad);
        if (x.bg) rule = rule.setBackground(x.bg);
        return rule.setRanges([sh.getRange(x.range)]).build();
      }));
    }
    if (s.banding) {
      try {
        sh.getRange(s.banding).applyRowBanding(SpreadsheetApp.BandingTheme.LIGHT_GREY)
          .setHeaderRowColor(THEME.head).setFirstRowColor('#ffffff').setSecondRowColor(THEME.band);
      } catch (e) { /* 이미 줄무늬 */ }
    }
    paint_(sh, s);
    if (s.charts) { // 다시 그려도 한 벌
      sh.getCharts().forEach(function (c) { sh.removeChart(c); });
      s.charts.forEach(function (c) {
        sh.insertChart(sh.newChart().asBarChart().addRange(sh.getRange(c.range)).setNumHeaders(1)
          .setPosition(c.row, c.col, 0, 0).setOption('title', c.title).setOption('colors', [THEME.mid, THEME.head])
          .setOption('legend', { position: 'bottom' }).setOption('width', 520).setOption('height', 340).build());
      });
    }
  });
  var names = specs.map(function (s) { return s.name; });
  specs.forEach(function (s, i) { ss.setActiveSheet(ss.getSheetByName(s.name)); ss.moveActiveSheet(i + 1); });
  ss.getSheets().forEach(function (sh) { // 새 스프레드시트의 빈 '시트1'
    if (names.indexOf(sh.getName()) < 0 && sh.getLastRow() === 0 && sh.getLastColumn() === 0) ss.deleteSheet(sh);
  });
  specs.forEach(function (s) { if (s.hidden) ss.getSheetByName(s.name).hideSheet(); }); // 순서를 바꾼 뒤 숨긴다(활성화하면 다시 보임)
  ss.setActiveSheet(ss.getSheetByName(names[0]));
  props.setProperty(BUILD_KEY, 'done');
}

/** 디자인: 칸 모양·열 너비·줄 높이·탭 색·격자 */
function paint_(sh, s) {
  (s.styles || []).forEach(function (x) {
    var g = sh.getRange(x.range);
    if (x.bg) g.setBackground(x.bg);
    if (x.color) g.setFontColor(x.color);
    if (x.bold) g.setFontWeight('bold');
    if (x.size) g.setFontSize(x.size);
    if (x.align) g.setHorizontalAlignment(x.align);
    if (x.valign) g.setVerticalAlignment(x.valign);
    if (x.wrap) g.setWrap(true);
    var B = SpreadsheetApp.BorderStyle;
    if (x.border === 'grid') g.setBorder(true, true, true, true, null, true, THEME.line, B.SOLID); // 가로줄만 안쪽에
    else if (x.border === 'box') g.setBorder(true, true, true, true, null, null, THEME.line, B.SOLID);
    else if (x.border === 'top') g.setBorder(true, null, null, null, null, null, THEME.ink, B.SOLID_MEDIUM);
  });
  Object.keys(s.widths || {}).forEach(function (c) { sh.setColumnWidth(colIndex_(c), s.widths[c]); });
  Object.keys(s.heights || {}).forEach(function (r) { sh.setRowHeight(Number(r), s.heights[r]); });
  if (s.tab) sh.setTabColor(s.tab);
  if (s.grid === false) sh.setHiddenGridlines(true);
}

function colIndex_(c) {
  return c.split('').reduce(function (n, ch) { return n * 26 + ch.charCodeAt(0) - 64; }, 0);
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
  var r = readLedger_().rows.filter(function (x) { return x._row === row; })[0];
  var key = r ? encodeURIComponent(rowKey_(r)) : ''; // 창이 열린 사이 정렬·행 추가로 행 번호가 바뀌어도 같은 건을 찾는다
  var html = HtmlService.createHtmlOutput(SIDEBAR_HTML.replace('data-mode="entry"', 'data-mode="attach" data-row="' + row + '" data-key="' + key + '"'))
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

/** 파일을 하나씩 올리며 done 에 쌓는다 — 중간에 실패해도 앞에서 올린 파일은 done 에 남는다(다시 올리면 둘이 됨) */
function upload_(folder, files, serial, form, startSeq, done) {
  done = done || [];
  (files || []).forEach(function (f, i) {
    var name = evidenceName(serial, form.거래일, form.세세목, form.지급처, form.금액, extOf(f.name), startSeq + i);
    var blob = Utilities.newBlob(Utilities.base64Decode(f.data), f.mimeType || 'application/octet-stream', name);
    var file = folder.createFile(blob);
    done.push({ id: file.getId(), name: name });
  });
  return done;
}

/** 비고가 비었을 때만 첫 증빙을 링크한다 — 적어 둔 글·다른 링크는 그대로 둔다 */
function linkFirst_(L, row, links) {
  var bi = L.cols.indexOf('비고');
  if (bi < 0 || !links.length) return;
  var cell = L.sheet.getRange(row, bi + 1);
  if (!blank(cell.getValues()[0][0]) || cell.getFormulas()[0][0]) return;
  cell.setFormula(linkFormula(links[0].id, links[0].name));
}

/**
 * 폼 저장. form = {세세목, 거래일 'YYYY-MM-DD', 지급처, 금액, 내용, 지급방법, 재원구분, files:[{name,mimeType,data(base64)}], force, userName}
 * 같은 지급처·금액·거래일 건이 있고 forceDup 이 아니면 {needConfirm, dup:{row, 연번}},
 * 잔액이 모자라고 force 가 아니면 {needConfirm, balance} 를 돌려주고 저장하지 않는다.
 */
function saveEntry(form) {
  var conf = readConfig_();
  var cat = conf.cats.filter(function (x) { return x.세세목 === form.세세목; })[0];
  if (!cat) throw new Error("세세목 '" + form.세세목 + "' 이(가) 비목표에 없습니다");
  if (!isNum(form.금액) || form.금액 <= 0) throw new Error('금액은 0보다 큰 숫자로 적어 주세요');
  if (!isoDate(form.거래일)) throw new Error('거래일을 날짜(예: 2026-03-15)로 적어 주세요');
  checkFiles_(form.files);
  var lock = LockService.getDocumentLock();
  if (!lock.tryLock(30000)) throw new Error(LOCK_MSG);
  try {
    var L = readLedger_(); // 잠금 안에서 읽는다: 그 사이 다른 사람이 쓴 행·연번·잔액 반영
    if (!form.forceDup) {
      var dup = findDuplicate(L.rows, form);
      if (dup) return { needConfirm: true, dup: { row: dup._row, 연번: dup.연번 } };
    }
    if (!form.force) {
      var b = balance(cat, L.rows, form.금액);
      if (b.after < 0) return { needConfirm: true, balance: b };
    }
    var auto = autoColumns(L.rows, L.cols, KNOWN_AUTO);
    // 연번·입력자 등 자동 열은 빈 행에도 수식(ROW()-1 등)이 있을 수 있어 빈 행 판정·연번 계산에서 뺀다
    var mine = WRITE_COLS.filter(function (c) { return KNOWN_AUTO.indexOf(c) < 0; });
    var row = findFreeRow(L.rows, L.cols, auto, mine);
    if (row === null) row = (L.rows.length ? L.rows[L.rows.length - 1]._row : 1) + 1;
    ensureRows_(L.sheet, row); // 새 시트는 1,000행 — 넘으면 늘린다
    var serial = takeSerial_(L.rows);
    var who = user_(form.userName);
    var values = { 연번: serial, 세세목: form.세세목, 금액: form.금액, 거래일: form.거래일, 내용: form.내용 || '',
      지급처: form.지급처 || '', 지급방법: form.지급방법 || '', 재원구분: form.재원구분 || '', 입력자: who, 입력시각: now_() };
    var root = form.files && form.files.length ? root_() : null; // 폴더를 못 열면 행도 쓰지 않는다
    writeRow_(L, row, values);
    SpreadsheetApp.flush();
    var back = L.sheet.getRange(row, 1, 1, L.cols.length).getValues()[0];
    ['연번', '세세목', '금액'].forEach(function (c) {
      var j = L.cols.indexOf(c);
      if (j >= 0 && String(back[j]) !== String(values[c])) {
        throw new Error(row + '행: 저장하는 사이 다른 입력과 겹쳤습니다. 그 행을 확인하고 필요하면 다시 저장하세요');
      }
    });
    var links = [], err = null;
    if (root) {
      // 행은 이미 저장됨 → 올리기가 실패해도 오류로 끝내지 않고 알린다(다시 저장하면 같은 건이 두 줄이 됨).
      // 실패 전에 올린 파일은 링크해 둔다
      try { upload_(ensureFolder_(root, evidenceFolder(cat).slice(1)), form.files, serial, form, 1, links); } catch (e) { err = e; }
      try { linkFirst_(L, row, links); } catch (e) { err = err || e; }
    }
    var res = { row: row, 연번: serial, links: links };
    if (err) res.uploadError = String(err && err.message || err);
    return res;
  } finally {
    lock.releaseLock();
  }
}

/**
 * 다음 연번(잠금 안에서 부른다). 지금까지 매긴 가장 큰 번호를 문서에 기억한다:
 * 행을 지워도 그 번호를 다시 쓰지 않는다 — 남은 증빙(0003_…)이 새 건에 붙지 않게.
 */
function takeSerial_(rows) {
  var props = PropertiesService.getDocumentProperties();
  var high = Number(props.getProperty(SERIAL_KEY) || 0);
  var serial = Math.max(nextSerial(rows.filter(hasData)), (isNum(high) ? high : 0) + 1);
  props.setProperty(SERIAL_KEY, String(serial));
  return serial;
}

/** 수식으로 읽힐 글(=, +, -, @ 로 시작)은 ' 를 붙여 글로 둔다 */
function text_(v) {
  return typeof v === 'string' && /^[=+\-@]/.test(v) ? "'" + v : v;
}

/** WRITE_COLS 중 시트에 있는 열을 이어진 묶음마다 한 번에 쓴다(사이의 비목·전표제출 등은 건드리지 않음) */
function writeRow_(L, row, values) {
  var idx = WRITE_COLS.map(function (c) { return L.cols.indexOf(c); }).filter(function (j) { return j >= 0; })
    .sort(function (a, b) { return a - b; });
  for (var k = 0; k < idx.length;) {
    var start = idx[k], line = [];
    while (k < idx.length && idx[k] === start + line.length) {
      var c = L.cols[idx[k]];
      line.push(c === '내용' || c === '지급처' ? text_(values[c]) : values[c]);
      k++;
    }
    L.sheet.getRange(row, start + 1, 1, line.length).setValues([line]);
  }
}

/** 집행 건을 알아보는 표시: 행 번호 대신 연번·세세목·날짜·지급처·금액 */
function rowKey_(r) {
  return JSON.stringify(['연번', '세세목', '거래일', '전표제출', '지급처', '금액'].map(function (k) {
    var v = r[k];
    return v === null || v === undefined ? '' : String(v); // 날짜는 readLedger_ 가 이미 글로 바꿈
  }));
}

/** 이미 있는 행에 증빙 추가(교체하지 않음). 비고가 비었으면 첫 파일을 링크한다.
 *  key(창을 열 때 고른 건)가 있으면 잠금 안에서 그 건을 다시 찾는다 — 행이 밀렸으면 옮겨 간 행으로.
 *  돌려주는 key 는 지금 그 건의 표시(연번을 새로 매기면 바뀐다) — 창은 다음 올리기에 그것을 쓴다.
 *  일부 파일만 올라가도 오류로 끝내지 않는다: 올린 파일은 links, 실패는 uploadError. */
function attachToRow(row, files, key) {
  checkFiles_(files);
  var lock = LockService.getDocumentLock();
  if (!lock.tryLock(30000)) throw new Error(LOCK_MSG);
  try {
    var L = readLedger_();
    var r = L.rows.filter(function (x) { return x._row === row; })[0];
    if (key && (!r || rowKey_(r) !== key)) {
      var same = L.rows.filter(function (x) { return rowKey_(x) === key; });
      if (same.length !== 1) throw new Error('창을 연 뒤 집행내역이 바뀌어 고른 건을 찾지 못했습니다. 행을 다시 고른 뒤 사업비 > 증빙 올리기');
      r = same[0]; row = r._row;
    }
    var cat = r && readConfig_().cats.filter(function (x) { return x.세세목 === r.세세목; })[0];
    if (!r || !cat || !isoDate(r.거래일 || r.전표제출) || !isNum(r.금액)) {
      throw new Error(row + '행: 세세목·거래일·금액을 먼저 채워 주세요');
    }
    var folder = ensureFolder_(root_(), evidenceFolder(cat).slice(1)); // 연번을 매기기 전에: 폴더를 못 열면 행을 바꾸지 않는다
    if (blank(r.연번) && L.cols.indexOf('연번') >= 0 && r._formulas.indexOf('연번') < 0) { // 직접 적은 행: 연번을 매겨 적는다(0000_ 이름 방지)
      r.연번 = takeSerial_(L.rows);
      L.sheet.getRange(row, L.cols.indexOf('연번') + 1).setValue(r.연번);
    }
    var no = Number(r.연번);
    if (!(no > 0 && Math.floor(no) === no)) throw new Error(row + "행: 연번 '" + r.연번 + "' 은(는) 1 이상의 정수여야 합니다");
    var prefix = pad(Number(r.연번), 4) + '_';
    var have = 0, it = folder.getFiles();
    while (it.hasNext()) { if (it.next().getName().indexOf(prefix) === 0) have++; }
    var form = { 거래일: r.거래일 || r.전표제출, 세세목: r.세세목, 지급처: r.지급처, 금액: r.금액 };
    var links = [], err = null;
    try { upload_(folder, files, Number(r.연번), form, have + 1, links); } catch (e) { err = e; }
    try { linkFirst_(L, row, links); } catch (e) { err = err || e; }
    var res = { row: row, links: links, key: rowKey_(r) };
    if (err) res.uploadError = String(err && err.message || err);
    return res;
  } finally {
    lock.releaseLock();
  }
}

function runChecksMenu() {
  var L = readLedger_();
  var cats = readConfig_().cats;
  var files = listFiles_(root_(), [EVIDENCE_ROOT], []);
  var res = runChecks(L.rows, cats, files);
  var rows = [['기준 ' + now_(), '점검 ' + res.length + '건'], ['유형', '연번', '행', '내용']];
  res.forEach(function (c) { rows.push([c.유형, c.연번 === null ? '' : c.연번, c.행 || '', c.내용]); });
  if (!res.length) rows.push(['문제 없음']);
  writeSheet_(CHECKS, rows);
  return res.length;
}

function logTidy_(entries) {
  if (!entries.length) return;
  var sh = ss_().getSheetByName(TIDY_LOG) || ss_().insertSheet(TIDY_LOG);
  if (sh.getLastRow() === 0) sh.getRange(1, 1, 1, 6).setValues([['시각', '사람', '파일', '원래 위치', '새 위치', '결과']]);
  var at = sh.getLastRow() + 1;
  ensureRows_(sh, at + entries.length - 1); // 옮긴 뒤라 기록이 끊기면 되찾을 수 없다
  sh.getRange(at, 1, entries.length, 6).setValues(entries);
}

/** 계획대로 옮기고 이름을 바꾼다. 남의 파일 등으로 실패하면 건너뛰고 기록만(삭제 없음). */
function tidyEvidenceMenu() {
  // 저장과 겹치면 막 올라온 증빙을 짝 없는 파일로 보고 _미등록으로 옮기므로 잠근다
  var lock = LockService.getDocumentLock();
  if (!lock.tryLock(30000)) throw new Error(LOCK_MSG);
  try { return tidy_(); } finally { lock.releaseLock(); }
}

function tidy_() {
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

// ---------- 예산변경(요청 기록 · 승인 반영 · 반려) ----------
// 이력 = '예산변경이력' 시트(lib.js CHANGE_HEAD). 승인 = 집행현황 예산액(E) ← 변경 후, 예산변경(안)(M) 비움.
var STATUS_SHEET = '집행현황';
var CHANGE_SHEET = '예산변경이력';

function ask_(title, msg) {
  var ui = SpreadsheetApp.getUi();
  var r = ui.prompt(title, msg, ui.ButtonSet.OK_CANCEL);
  return r.getSelectedButton() === ui.Button.OK ? String(r.getResponseText()).trim() : null;
}

function locked_(fn) {
  var lock = LockService.getDocumentLock();
  if (!lock.tryLock(30000)) throw new Error(LOCK_MSG);
  try { return fn(); } finally { lock.releaseLock(); }
}

function today_() {
  return Utilities.formatDate(new Date(), tz_(), 'yyyy-MM-dd');
}

/** 집행현황 세세목 줄(C열 = 비목표 세세목) → {sheet, lines, text(사업비 문구), textRow} */
function statusLines_() {
  var sh = ss_().getSheetByName(STATUS_SHEET);
  if (!sh) throw new Error("'" + STATUS_SHEET + "' 시트가 없습니다");
  var bm = {};
  readConfig_().cats.forEach(function (c) { bm[c.세세목] = c.비목; });
  var vals = sh.getRange(1, 1, Math.max(1, sh.getLastRow()), 15).getValues();
  var out = { sheet: sh, lines: [], text: '', textRow: 0 }, seen = {};
  vals.forEach(function (v, i) {
    if (!out.textRow && typeof v[0] === 'string' && /사업비\s*:/.test(v[0])) { out.text = v[0]; out.textRow = i + 1; }
    var name = String(v[2]);
    if (Object.prototype.hasOwnProperty.call(bm, name) && !seen[name] && isNum(v[4])) {
      seen[name] = true;
      out.lines.push({ 비목: bm[name], 세세목: name, 예산: v[4], 변경예산: isNum(v[12]) ? v[12] : null, row: i + 1 });
    }
  });
  return out;
}

function readHistory_() {
  var sh = ss_().getSheetByName(CHANGE_SHEET);
  if (!sh || sh.getLastRow() < 2) return [];
  return readHistory(sh.getRange(1, 1, sh.getLastRow(), CHANGE_HEAD.length).getValues());
}

function writeHistory_(hist) {
  var sh = writeSheet_(CHANGE_SHEET, historyGrid(hist));
  if (hist.length) sh.getRange(2, 9, hist.length, 3).setNumberFormat('#,##0');
}

/** 요약 시트 재원 표('재원 | 예산' 머리글 아래)의 예산 칸을 고친다. */
function setSummaryFunds_(funds) {
  var sh = ss_().getSheetByName(SUMMARY);
  if (!sh) return;
  var vals = sh.getRange(1, 1, Math.max(1, sh.getLastRow()), 2).getValues();
  var head = -1;
  vals.forEach(function (v, i) { if (head < 0 && v[0] === '재원' && v[1] === '예산') head = i; });
  if (head < 0) return;
  for (var i = head + 1; i < vals.length && !blank(vals[i][0]); i++) {
    if (Object.prototype.hasOwnProperty.call(funds, vals[i][0])) sh.getRange(i + 1, 2).setValue(funds[vals[i][0]]);
  }
}

function requestChangeMenu() {
  var reason = ask_('예산변경 요청 기록', '집행현황 예산변경(안) 열에 적은 금액을 요청으로 기록합니다.\n변경 사유(예: 행사 축소에 따른 비목 조정)');
  if (reason === null) return null;
  return locked_(function () {
    var st = statusLines_();
    var r = changeRequest(readHistory_(), st.lines, today_(), reason);
    writeHistory_(r.hist);
    SpreadsheetApp.getUi().alert(r.차수 + '차 예산변경 요청을 기록했습니다(세세목 ' + r.want.length + '개). 승인되면 [예산변경 승인 반영]');
    return { 차수: r.차수, 세세목: r.want.length };
  });
}

function approveChangeMenu() {
  var day = ask_('예산변경 승인 반영', '승인일(예: 2026-12-20)');
  if (day === null) return null;
  if (!isoDate(day)) throw new Error('승인일은 YYYY-MM-DD 로 적어 주세요 (' + day + ')');
  var doc = ask_('예산변경 승인 반영', '승인 문서번호(없으면 빈칸으로 확인)');
  if (doc === null) return null;
  var st = statusLines_();
  var p = changeApprove(readHistory_(), st.lines);
  var funds = fundsFromText(st.text), given = null;
  if (p.after !== p.before && Object.keys(funds).length > 1) {
    given = {};
    var keys = Object.keys(funds);
    for (var i = 0; i < keys.length; i++) {
      var a = ask_('재원별 금액', '총액이 ' + money(p.before) + '원 → ' + money(p.after) + '원으로 바뀝니다.\n' + keys[i] + ' 금액(원)');
      if (a === null) return null;
      var v = Number(String(a).replace(/[,\s원]/g, ''));
      if (!isNum(v) || v < 0 || v !== Math.round(v)) throw new Error(keys[i] + ' 금액은 원 단위 숫자로 적어 주세요 (' + a + ')');
      given[keys[i]] = v;
    }
  }
  var nf = planFunds(funds, p.before, p.after, given);
  return locked_(function () {
    var s2 = statusLines_(), h2 = readHistory_(), p2 = changeApprove(h2, s2.lines); // 잠금 안에서 다시 읽는다
    if (p2.차수 !== p.차수 || p2.after !== p.after) throw new Error('그 사이 집행현황이 바뀌었습니다. 다시 실행해 주세요');
    s2.lines.forEach(function (x) {
      if (!Object.prototype.hasOwnProperty.call(p2.asked, x.세세목)) return;
      s2.sheet.getRange(x.row, 5).setValue(p2.asked[x.세세목]);
      s2.sheet.getRange(x.row, 13).setValue('');
    });
    if (nf !== null) {
      if (s2.textRow) s2.sheet.getRange(s2.textRow, 1).setValue(fundText(s2.text, nf, p2.after));
      setSummaryFunds_(nf);
    }
    writeHistory_(markChange(h2, p2.차수, { 상태: '승인', 승인일: day, 문서번호: doc || null }));
    SpreadsheetApp.getUi().alert(p2.차수 + '차 예산변경을 반영했습니다(총액 ' + money(p2.before) + ' → ' + money(p2.after) + '원)');
    return { 차수: p2.차수, before: p2.before, after: p2.after, 재원: nf };
  });
}

function rejectChangeMenu() {
  var reason = ask_('예산변경 반려', '반려 사유(없으면 빈칸으로 확인)');
  if (reason === null) return null;
  return locked_(function () {
    var st = statusLines_();
    var j = changeReject(readHistory_(), reason);
    st.lines.forEach(function (x) { if (j.names.indexOf(x.세세목) >= 0) st.sheet.getRange(x.row, 13).setValue(''); });
    writeHistory_(j.hist);
    SpreadsheetApp.getUi().alert(j.차수 + '차 예산변경 요청을 반려로 기록했습니다(예산액은 그대로)');
    return { 차수: j.차수, 세세목: j.names.length };
  });
}
