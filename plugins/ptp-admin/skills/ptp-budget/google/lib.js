// ptp-budget 시트 메뉴: 순수 로직 (구글 호출 없음). Apps Script 전역 함수 파일 — import/export 쓰지 않는다.
// 이름 규칙은 scripts/budget_model.py 와 같아야 한다(slug·safe_folder·evidence_relpath·build_categories).

var EVIDENCE_ROOT = '증빙';
var UNREGISTERED = '_미등록';
var COMPANY_RE = /\(주\)|㈜|주식회사|\(유\)|유한회사|\(재\)|\(사\)/g;
var DATA_KEYS = ['세세목', '금액', '지급처', '내용', '거래일', '전표제출', '결재일'];

function slug(name, maxlen) {
  if (maxlen === undefined) maxlen = 20;
  var s = String(name === null || name === undefined ? '' : name).replace(COMPANY_RE, '');
  s = s.replace(/[^0-9A-Za-z가-힣]/g, '');
  return s.slice(0, maxlen);
}

/** 중복 비교용 지급처 이름: slug 와 같게 다듬되 자르지 않는다. */
function payeeKey(name) {
  return slug(name, 1000000);
}

function safeFolder(name) {
  var s = String(name).replace(/\//g, '·').replace(/[\\:*?"<>|]/g, '');
  return s.replace(/\s+/g, ' ').trim();
}

function blank(v) {
  return v === null || v === undefined || v === '';
}

function isNum(v) {
  return typeof v === 'number' && isFinite(v);
}

/** 'YYYY-MM-DD' 이고 달력에 있는 날이면 그대로, 아니면 null. (Date 는 gas.js 가 문자열로 바꿔 넘긴다) */
function isoDate(v) {
  if (typeof v !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(v)) return null;
  var p = v.split('-').map(Number);
  var d = new Date(Date.UTC(p[0], p[1] - 1, p[2]));
  return d.getUTCFullYear() === p[0] && d.getUTCMonth() === p[1] - 1 && d.getUTCDate() === p[2] ? v : null;
}

function pad(n, w) {
  var s = String(n);
  while (s.length < w) s = '0' + s;
  return s;
}

/** 관항목 표 행 → 순번 붙은 세세목 목록. 비목순번 = 비목 등장 순서, 세세목순번 = 비목 안 순서. */
function buildCategories(rows) {
  var out = [], order = {}, count = {}, n = 0;
  rows.forEach(function (r) {
    if (blank(r.세세목) || blank(r.비목)) return;
    var bm = String(r.비목);
    if (!(bm in order)) order[bm] = ++n;
    count[bm] = (count[bm] || 0) + 1;
    out.push({
      비목: bm, 세목: blank(r.세목) ? '' : String(r.세목), 세세목: String(r.세세목),
      비목순번: order[bm], 세세목순번: count[bm],
      예산: isNum(r.예산) ? r.예산 : 0, 변경예산: isNum(r.변경예산) ? r.변경예산 : null,
    });
  });
  return out;
}

function evidenceFolder(cat) {
  return [EVIDENCE_ROOT, cat.비목순번 + '_' + safeFolder(cat.비목), pad(cat.세세목순번, 2) + '_' + safeFolder(cat.세세목)];
}

function evidenceName(no, tradeDate, 세세목, 지급처, 금액, ext, seq) {
  ext = String(ext || '').toLowerCase();
  if (ext && ext.charAt(0) !== '.') ext = '.' + ext;
  var tail = seq && seq > 1 ? '_' + seq : '';
  return pad(Number(no), 4) + '_' + String(tradeDate).replace(/-/g, '') + '_' + slug(세세목) + '_' + slug(지급처) +
    '_' + Math.round(Number(금액)) + tail + ext;
}

function extOf(name) {
  var i = String(name).lastIndexOf('.');
  return i > 0 ? String(name).slice(i).toLowerCase() : '';
}

function linkFormula(id, name) {
  return '=HYPERLINK("https://drive.google.com/file/d/' + id + '/view","' + String(name).replace(/"/g, '""') + '")';
}

/** HYPERLINK 수식·주소에서 드라이브 파일 ID. 드라이브 주소가 아니면 null. */
function driveId(text) {
  var m = /drive\.google\.com\/file\/d\/([\w-]+)/.exec(String(text || '')) ||
    /drive\.google\.com\/open\?id=([\w-]+)/.exec(String(text || ''));
  return m ? m[1] : null;
}

function nextSerial(rows) {
  var max = 0;
  rows.forEach(function (r) {
    var n = typeof r.연번 === 'string' ? Number(r.연번) : r.연번;
    if (isNum(n) && n > max) max = n;
  });
  return Math.floor(max) + 1;
}

function hasData(r) {
  return !!r._link || DATA_KEYS.some(function (k) { return !blank(r[k]); });
}

/** 자동 열 = 아는 자동 열(연번·비목·세목·입력자…) + 모든 행에 수식이 있는 열. 표 열 순서. */
function autoColumns(rows, cols, known) {
  known = known || [];
  return cols.filter(function (c) {
    return known.indexOf(c) >= 0 || (rows.length > 0 && rows.every(function (r) { return r._formulas.indexOf(c) >= 0; }));
  });
}

/** 마지막으로 찬 행 다음 빈 행 번호(없으면 null → 표를 늘린다). 찬 행 = 링크가 있거나, 자동 열이 아닌 칸(새로 쓸 칸은 늘 봄)에 값·수식. */
function findFreeRow(rows, cols, autoCols, writeCols) {
  var look = cols.filter(function (c) { return autoCols.indexOf(c) < 0 || writeCols.indexOf(c) >= 0; });
  var last = -1;
  rows.forEach(function (r, i) {
    var used = !!r._link || look.some(function (c) { return !blank(r[c]) || r._formulas.indexOf(c) >= 0; });
    if (used) last = i;
  });
  return last + 1 < rows.length ? rows[last + 1]._row : null;
}

function budgetOf(cat) {
  return cat.변경예산 !== null && cat.변경예산 !== undefined ? cat.변경예산 : cat.예산;
}

/** 잔액 미리보기: 예산(변경안 우선) − 입력된 모든 건(전표 미제출 포함) − 이번 건. */
function balance(cat, rows, amount) {
  var entered = 0;
  rows.forEach(function (r) {
    if (r.세세목 === cat.세세목 && isNum(r.금액)) entered += r.금액;
  });
  var budget = budgetOf(cat);
  return { budget: budget, entered: entered, after: budget - entered - (Number(amount) || 0) };
}

/** 같은 지급처(띄어쓰기·기호 무시)·금액·거래일인 행(거래일이 빈 쪽은 같은 것으로). 없으면 null — 점검의 '중복 의심'과 같은 기준 */
function findDuplicate(rows, form) {
  var key = payeeKey(form.지급처), d = isoDate(form.거래일);
  if (!key || !isNum(form.금액)) return null;
  return rows.filter(function (r) {
    var rd = isoDate(r.거래일);
    return payeeKey(r.지급처) === key && r.금액 === form.금액 && (!d || !rd || rd === d);
  })[0] || null;
}

function money(v) {
  return isNum(v) ? Math.round(v).toLocaleString('en-US') : String(blank(v) ? 0 : v);
}

function isUnregistered(f) {
  return f.path.indexOf(UNREGISTERED) >= 0;
}

/** 링크 파일이 아닌데 이름이 어느 행의 '연번4_' 로 시작하면 그 행의 덧붙은 증빙. */
function prefixOwner(name, rows) {
  for (var i = 0; i < rows.length; i++) {
    var n = Number(rows[i].연번);
    if (isNum(n) && n > 0 && String(name).indexOf(pad(n, 4) + '_') === 0) return rows[i];
  }
  return null;
}

/** 정산 점검. files = [{id, name, path:[폴더 이름…], trashed}] (증빙 폴더 아래 전부). */
function runChecks(rows, cats, files) {
  var out = [];
  var at = null; // 지금 보는 행 번호(직접 적은 행은 연번이 없어 행으로 찾는다)
  function add(kind, no, text) { out.push({ 유형: kind, 연번: blank(no) ? null : no, 행: at, 내용: text }); }
  var used = rows.filter(hasData);
  var byName = {};
  cats.forEach(function (c) { byName[c.세세목] = c; });
  var live = {};
  files.forEach(function (f) { if (!f.trashed) live[f.id] = f; });
  var linkCount = {};
  used.forEach(function (r) { if (r._link) linkCount[r._link.id] = (linkCount[r._link.id] || 0) + 1; });
  var seen = [];
  used.forEach(function (r) {
    var no = r.연번;
    at = r._row || null;
    var desc = ((r.지급처 || '') + ' ' + money(r.금액) + '원').trim();
    if (blank(r.금액)) add('금액 오류', no, desc + ' (금액 빈 칸 → 집행액에 안 잡힘)');
    else if (!isNum(r.금액)) add('금액 오류', no, desc + ' (숫자가 아닌 글자)');
    ['전표제출', '결재일'].forEach(function (k) {
      if (!blank(r[k]) && !isoDate(r[k])) add('날짜 오류', no, k + " '" + r[k] + "'");
    });
    if (!isoDate(r.전표제출)) add('전표제출 없음', no, desc);
    if (!r._link) add('증빙 링크 없음', no, desc);
    else if (!live[r._link.id]) add('증빙 누락', no, desc);
    else if (linkCount[r._link.id] > 1) add('링크 중복', no, desc + ' → 다른 행과 같은 파일');
    // 재원구분 열은 재원이 2가지 이상인 사업에만 있다. 빈 칸이면 재원별 집행에 안 잡힌다
    if ('재원구분' in r && blank(r.재원구분)) add('재원 미지정', no, desc + ' → 국비·시비 등 재원을 적기');
    if (blank(r.세세목)) add('세세목 미분류', no, desc + ' (세세목 빈 칸)');
    else if (!byName[r.세세목]) add('세세목 미분류', no, "'" + r.세세목 + "'");
    var key = payeeKey(r.지급처);
    if (key && isNum(r.금액)) {
      var d = isoDate(r.거래일);
      var hit = seen.filter(function (s) { return s.key === key && s.amt === r.금액 && (!d || !s.d || s.d === d); })[0];
      if (hit) add('중복 의심', no, desc + ' (기존 #' + hit.no + ')');
      seen.push({ key: key, amt: r.금액, d: d, no: no });
    }
  });
  at = null;
  cats.forEach(function (c) {
    var spent = 0;
    used.forEach(function (r) { if (r.세세목 === c.세세목 && isNum(r.금액) && isoDate(r.전표제출)) spent += r.금액; });
    var budget = budgetOf(c);
    if (spent > budget) add('예산 초과', null, c.세세목 + ' 집행 ' + money(spent) + '원 > 예산 ' + money(budget) + '원');
  });
  files.forEach(function (f) {
    if (f.trashed || isUnregistered(f) || linkCount[f.id] || prefixOwner(f.name, used)) return;
    add('미등록 증빙', null, f.path.concat([f.name]).join('/'));
  });
  return out;
}

/** 붙임 번호: 연번_거래일_세세목_지급처_금액[_n].확장자 의 n(없으면 0). 그 꼴이 아닌 옛 이름은 끝의 _n */
function seqOf(name) {
  var stem = String(name).replace(/\.[^.]*$/, '');
  var p = stem.split('_');
  if (/^\d{4}$/.test(p[0]) && /^\d{8}$/.test(p[1] || '')) {
    if (p.length === 5) return 0;
    if (p.length === 6 && /^\d+$/.test(p[5])) return Number(p[5]);
  }
  var m = /_(\d+)$/.exec(stem);
  return m ? Number(m[1]) : 0;
}

function samePath(a, b) {
  return a.length === b.length && a.every(function (x, i) { return x === b[i]; });
}

/** 증빙 정리 계획: 행 정보로 만든 폴더·이름과 다른 파일은 옮기고, 짝 없는 파일은 _미등록으로(삭제 없음).
 *  본 증빙은 비고 링크 파일. 비고에 링크가 없으면(메모를 남겨 링크를 걸지 않은 행 등) 연번이 붙은 첫 파일. */
function planTidy(rows, cats, files) {
  var used = rows.filter(hasData);
  var byName = {}, byId = {};
  cats.forEach(function (c) { byName[c.세세목] = c; });
  files.forEach(function (f) { byId[f.id] = f; });
  var moves = [], owned = {};
  used.forEach(function (r) {
    var main = r._link && byId[r._link.id] || null;
    if (main) owned[main.id] = true;
    var cat = byName[r.세세목];
    var d = isoDate(r.거래일) || isoDate(r.전표제출);
    var n = Number(r.연번);
    if (!cat || !d || !isNum(n) || !isNum(r.금액)) return;
    var folder = evidenceFolder(cat);
    var extra = files.filter(function (f) {
      return (!main || f.id !== main.id) && !f.trashed && !isUnregistered(f) && prefixOwner(f.name, [r]);
    }).sort(function (a, b) {  // 붙임 번호는 숫자로(_10 이 _2 뒤), 번호 없는 파일이 맨 앞
      var d = seqOf(a.name) - seqOf(b.name);
      return d || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0);
    });
    if (!main) main = extra.shift(); // 이름순 첫 파일(0003_….pdf 가 0003_…_2.pdf 보다 앞)
    if (!main) return;
    owned[main.id] = true;
    var want = evidenceName(n, d, r.세세목, r.지급처, r.금액, extOf(main.name));
    if (!samePath(main.path, folder) || main.name !== want) moves.push({ fileId: main.id, folder: folder, name: want });
    extra.forEach(function (f, i) {
      owned[f.id] = true;
      var nm = evidenceName(n, d, r.세세목, r.지급처, r.금액, extOf(f.name), i + 2);
      if (!samePath(f.path, folder) || f.name !== nm) moves.push({ fileId: f.id, folder: folder, name: nm });
    });
  });
  var orphans = files.filter(function (f) {
    return !f.trashed && !isUnregistered(f) && !owned[f.id] && !prefixOwner(f.name, used);
  }).map(function (f) { return f.id; });
  return { moves: moves, orphans: orphans };
}
