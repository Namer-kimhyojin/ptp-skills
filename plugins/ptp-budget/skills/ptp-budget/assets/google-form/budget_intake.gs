/**
 * 사업비 접수함 (ptp-budget) — 구글 시트 > 확장 프로그램 > Apps Script 에 통째로 붙여 넣는다.
 *
 * 시트 탭
 *   예산  : form_intake.py sheet 로 만든 CSV를 가져온다(비목·세목·세세목·예산·엑셀집행·기준일·등록접수번호)
 *   설정  : A열 이름, B열 값. 담당자메일 / 영수증폴더ID / 경고비율 / 제출자확인메일 / 폼주소(자동)
 *   폼 응답 시트 : setupForm() 이 폼을 이 시트에 연결하면 생긴다(접수번호 열은 스크립트가 붙임)
 *
 * 함수
 *   setupForm()      폼 만들기 + 제출 트리거 설치 (한 번만 실행)
 *   refreshChoices() 예산 탭이 바뀐 뒤 세세목 목록 다시 넣기
 *   onBudgetFormSubmit(e)  제출마다 자동: 접수번호, 영수증 이름 바꾸기·폴더 이동, 알림 메일
 *
 * 영수증(파일 업로드) 질문은 Apps Script 로 만들 수 없어 폼 편집 화면에서 직접 넣는다(references/google-form.md).
 */

var Q = {
  date: '사용일',
  payee: '지급처',
  amount: '금액(원, 부가세 포함)',
  cat: '세세목',
  pay: '지급방법',
  memo: '사용 내용',
  receipt: '영수증',
};
var PAY_METHODS = ['세금계산서', '계좌이체', '카드', '지로'];
var NO_HEADER = '접수번호';

function setupForm() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  if (ss.getFormUrl()) throw new Error('이미 폼이 연결되어 있습니다: ' + ss.getFormUrl());
  var cats = budget_().map(function (b) { return b.cat; });
  if (!cats.length) throw new Error("'예산' 탭에 세세목이 없습니다. form_intake.py sheet 로 만든 CSV를 먼저 가져오세요");

  var form = FormApp.create(ss.getName() + ' 사업비 사용 접수');
  form.setDescription('사업비를 쓴 뒤 영수증 사진과 함께 제출해 주세요. 한 번에 한 건(영수증 1장)씩 제출합니다.');
  form.setCollectEmail(true);
  form.addDateItem().setTitle(Q.date).setRequired(true);
  form.addTextItem().setTitle(Q.payee).setHelpText('영수증의 상호 그대로').setRequired(true);
  form.addTextItem().setTitle(Q.amount).setHelpText('숫자만. 예: 84000')
    .setValidation(FormApp.createTextValidation().requireWholeNumber().build()).setRequired(true);
  form.addListItem().setTitle(Q.cat).setChoiceValues(cats).setRequired(true);
  form.addMultipleChoiceItem().setTitle(Q.pay).setChoiceValues(PAY_METHODS).setRequired(true);
  form.addParagraphTextItem().setTitle(Q.memo).setHelpText('예: 식대 4인(사업 회의)');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());

  ScriptApp.newTrigger('onBudgetFormSubmit').forSpreadsheet(ss).onFormSubmit().create();
  setSetting_('폼주소', form.getPublishedUrl());
  setSetting_('폼편집', form.getEditUrl());
  Logger.log('폼을 만들었습니다. 편집 화면에서 "영수증" 파일 업로드 질문을 추가하세요: ' + form.getEditUrl());
}

function refreshChoices() {
  var url = SpreadsheetApp.getActiveSpreadsheet().getFormUrl();
  if (!url) throw new Error('연결된 폼이 없습니다. setupForm() 을 먼저 실행하세요');
  var form = FormApp.openByUrl(url);
  var cats = budget_().map(function (b) { return b.cat; });
  var items = form.getItems(FormApp.ItemType.LIST);
  for (var i = 0; i < items.length; i++) {
    if (items[i].getTitle() === Q.cat) {
      items[i].asListItem().setChoiceValues(cats);
      Logger.log('세세목 ' + cats.length + '개로 바꿨습니다');
      return;
    }
  }
  throw new Error("폼에서 '" + Q.cat + "' 질문을 찾지 못했습니다");
}

function onBudgetFormSubmit(e) {
  var sheet = e.range.getSheet();
  var row = e.range.getRow();
  var lock = LockService.getScriptLock();
  lock.waitLock(30000); // 동시에 두 건이 들어와도 접수번호가 겹치지 않게
  var no;
  try {
    var col = noColumn_(sheet);
    var n = String(row - 1);
    no = 'R' + (n.length < 4 ? ('000' + n).slice(-4) : n); // 1만 건이 넘어도 자르지 않는다
    sheet.getRange(row, col).setValue(no);
  } finally {
    lock.releaseLock();
  }

  var v = function (title) { return first_(e.namedValues, title); };
  var amount = Number(String(v(Q.amount)).replace(/[^\d]/g, '')) || 0;
  var cat = v(Q.cat);
  var files = renameReceipts_(no, v(Q.receipt));

  var all = budget_();
  var b = all.filter(function (x) { return x.cat === cat; })[0];
  var lines = [
    '접수번호: ' + no,
    '사용일: ' + v(Q.date),
    '지급처: ' + v(Q.payee),
    '금액: ' + won_(amount),
    '세세목: ' + cat,
    '지급방법: ' + v(Q.pay),
    '사용 내용: ' + v(Q.memo),
    '제출자: ' + (emailOf_(e.namedValues) || '(수집 안 됨)'),
    '영수증: ' + (files.length ? files.join(', ') : '없음 — 제출자에게 요청'),
  ];
  var warn = '';
  if (b) {
    var allRegistered = all.reduce(function (a, x) { return a.concat(x.registered); }, []); // 증빙 확인으로 세세목이 바뀐 접수도 제외
    var pending = pendingAmount_(sheet, cat, allRegistered); // 이번 건 포함, 엑셀에 아직 안 들어간 접수
    var used = b.spent + pending;
    var left = b.budget - used;
    lines.push('', '[' + cat + '] 예산 ' + won_(b.budget) + ' · 엑셀 집행 ' + won_(b.spent) + '(' + b.asof + ' 기준)'
      + ' · 미등록 접수 ' + won_(pending) + ' · 예상 잔액 ' + won_(left));
    var ratio = Number(setting_('경고비율')) || 0.9;
    if (left < 0) warn = '[예산 초과] ';
    else if (b.budget > 0 && used / b.budget >= ratio) warn = '[잔액 주의] ';
  } else {
    warn = '[세세목 확인] ';
    lines.push('', "'예산' 탭에 이 세세목이 없습니다. 예산 탭을 새로 가져왔는지 확인하세요.");
  }
  lines.push('', '시트: ' + SpreadsheetApp.getActiveSpreadsheet().getUrl());

  var to = setting_('담당자메일');
  var subject = warn + '[사업비 접수] ' + no + ' ' + cat + ' ' + won_(amount) + ' · ' + v(Q.payee);
  if (to) MailApp.sendEmail({ to: to, subject: subject, body: lines.join('\n'), name: '사업비 접수함' });

  var who = emailOf_(e.namedValues);
  if (who && /^(예|y|yes|true)$/i.test(String(setting_('제출자확인메일') || ''))) {
    MailApp.sendEmail({
      to: who, name: '사업비 접수함',
      subject: '[사업비 접수 완료] ' + no + ' ' + won_(amount) + ' · ' + v(Q.payee),
      body: '접수되었습니다. 담당자가 영수증을 확인한 뒤 집행내역에 등록합니다.\n\n' + lines.slice(0, 9).join('\n'),
    });
  }
}

// ---------- 도우미 ----------

function budget_() {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('예산');
  if (!sh) return [];
  var rows = sh.getDataRange().getValues();
  var h = rows.shift().map(String);
  var c = function (name) { return h.indexOf(name); };
  return rows.filter(function (r) { return r[c('세세목')]; }).map(function (r) {
    var asof = r[c('기준일')];
    return {
      cat: String(r[c('세세목')]),
      budget: Number(r[c('예산')]) || 0,
      spent: Number(r[c('엑셀집행')]) || 0,
      asof: asof instanceof Date ? Utilities.formatDate(asof, Session.getScriptTimeZone(), 'yyyy-MM-dd') : String(asof),
      registered: String(r[c('등록접수번호')] || '').split(',').map(function (s) { return s.trim(); })
        .filter(String),
    };
  });
}

function pendingAmount_(sheet, cat, registered) {
  var rows = sheet.getDataRange().getValues();
  var h = rows.shift().map(String);
  var ci = h.indexOf(Q.cat), ai = h.indexOf(Q.amount), ni = h.indexOf(NO_HEADER);
  if (ci < 0 || ai < 0) return 0;
  var sum = 0;
  rows.forEach(function (r) {
    if (String(r[ci]) !== cat) return;
    if (ni >= 0 && registered.indexOf(String(r[ni])) >= 0) return; // 이미 엑셀에 등록됨 → 엑셀집행에 들어 있음
    sum += Number(String(r[ai]).replace(/[^\d]/g, '')) || 0;
  });
  return sum;
}

function noColumn_(sheet) {
  var lastCol = sheet.getLastColumn();
  var h = sheet.getRange(1, 1, 1, lastCol).getValues()[0].map(String);
  var i = h.indexOf(NO_HEADER);
  if (i >= 0) return i + 1;
  sheet.getRange(1, lastCol + 1).setValue(NO_HEADER);
  return lastCol + 1;
}

function renameReceipts_(no, answer) {
  var ids = String(answer || '').split(',').map(function (u) {
    var m = u.match(/[?&]id=([\w-]+)/) || u.match(/\/d\/([\w-]+)/);
    return m ? m[1] : null;
  }).filter(Boolean);
  var folderId = setting_('영수증폴더ID');
  var folder = folderId ? DriveApp.getFolderById(folderId) : null;
  return ids.map(function (id) {
    var f = DriveApp.getFileById(id);
    var name = f.getName();
    if (name.indexOf(no + '_') !== 0) f.setName(no + '_' + name);
    if (folder) f.moveTo(folder);
    return f.getUrl();
  });
}

function first_(named, title) {
  var keys = Object.keys(named || {});
  for (var i = 0; i < keys.length; i++) {
    if (keys[i] === title || keys[i].indexOf(title) === 0) return String((named[keys[i]] || [''])[0]);
  }
  return '';
}

function emailOf_(named) {
  var keys = Object.keys(named || {});
  for (var i = 0; i < keys.length; i++) {
    if (/이메일|email/i.test(keys[i])) return String((named[keys[i]] || [''])[0]);
  }
  return '';
}

function setting_(key) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('설정');
  if (!sh) return '';
  var rows = sh.getDataRange().getValues();
  for (var i = 0; i < rows.length; i++) if (String(rows[i][0]).trim() === key) return rows[i][1];
  return '';
}

function setSetting_(key, value) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName('설정') || ss.insertSheet('설정');
  var rows = sh.getDataRange().getValues();
  for (var i = 0; i < rows.length; i++) {
    if (String(rows[i][0]).trim() === key) { sh.getRange(i + 1, 2).setValue(value); return; }
  }
  sh.appendRow([key, value]);
}

function won_(n) {
  var s = String(Math.round(Number(n) || 0));
  return s.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원';
}
