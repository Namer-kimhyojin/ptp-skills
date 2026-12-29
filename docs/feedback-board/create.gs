/**
 * 스킬 수정요청 게시판 한 번에 만들기: 구글 폼 + 응답 시트 + 공개목록 탭 + 새 의견 메일 알림
 *
 * 붙이는 곳: script.google.com › 새 프로젝트 (이 파일 하나만)
 * 실행: 위쪽 함수 목록에서 createBoard 선택 › 실행 › 권한 허용
 * 결과: 실행 로그에 사이트 설정 3개 중 2개(formUrl, skillEntry)와 응답 시트 주소가 나온다
 * 남은 수작업: 응답 시트 › 파일 › 공유 › 웹에 게시 › '공개목록' 탭 · CSV → csvUrl
 * 받는 사람: 이 스크립트를 실행한 계정 + 스크립트 속성 NOTIFY_CC(선택). 주소를 코드에 적지 않는다.
 * 안내: docs/feedback-board/setup.md
 */

var BOARD_TITLE = '포항TP 업무 스킬 수정요청';
var BOARD_KINDS = ['고쳐 주세요', '바꿔 주세요', '추가해 주세요'];
var BOARD_STATES = ['접수', '검토 중', '반영', '보류'];
// 스킬 드롭다운 보기 = 스킬 사이트의 한글 제목(skills/*/catalog.yaml title). 스킬이 늘면 폼에도 보기를 추가한다.
var BOARD_SKILLS = ['보도자료 작성', 'SNS 홍보물 제작·게시', '회의 결과문서 작성', '계약 업무 안내', '공고레이더',
  '발표자료 제작', '평가위원회 안내자료', '보고서 자동 작성', 'RCMS 집행 등록', '사업비 관리·정산', '시내출장비 정산', '업추비 대장 설치', '맞춤 이미지 생성', '기타·새 스킬'];

function createBoard() {
  var form = FormApp.create(BOARD_TITLE);
  form.setDescription('공개된 요청은 누구나 볼 수 있습니다. 이름·연락처 같은 개인정보와 내부 비공개 자료는 적지 마세요.');
  form.setCollectEmail(false);
  form.setLimitOneResponsePerUser(false);
  form.setAllowResponseEdits(false);
  form.setConfirmationMessage('보내 주셔서 고맙습니다. 담당 부서가 확인한 뒤 스킬 사이트 수정요청 화면에 올립니다.');
  try { form.setRequireLogin(false); } catch (err) { /* 개인 계정에는 없는 설정 */ }

  var skill = form.addListItem().setTitle('스킬').setChoiceValues(BOARD_SKILLS)
    .setHelpText('스킬 화면에서 들어오면 자동으로 골라져 있습니다.').setRequired(true);
  form.addMultipleChoiceItem().setTitle('요청 종류').setChoiceValues(BOARD_KINDS).setRequired(true);
  form.addParagraphTextItem().setTitle('내용')
    .setHelpText('어떤 요청에 어떤 결과가 나왔고, 어떻게 되면 좋은지 적어 주세요.').setRequired(true);
  form.addCheckboxItem().setTitle('확인')
    .setChoiceValues(['개인정보와 내부 비공개 자료는 적지 않았습니다.']).setRequired(true);
  try { form.setPublished(true); } catch (err) { /* 게시 설정이 없는 옛 폼 */ }

  var ss = SpreadsheetApp.create(BOARD_TITLE + ' (응답)');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  SpreadsheetApp.flush();
  var sheets = ss.getSheets();
  var resp = sheets.filter(function (s) { return s.getFormUrl(); })[0];
  sheets.forEach(function (s) { if (s.getSheetId() !== resp.getSheetId()) ss.deleteSheet(s); });
  resp.setName('응답');

  // 관리 열. 체크박스는 '데이터 확인'으로만 건다(FALSE 값을 채우면 새 응답이 그 아래로 밀린다).
  resp.getRange('F1:H1').setValues([['공개', '상태', '답변']]).setFontWeight('bold');
  resp.getRange('F2:F').setDataValidation(SpreadsheetApp.newDataValidation().requireCheckbox().build());
  resp.getRange('G2:G').setDataValidation(
    SpreadsheetApp.newDataValidation().requireValueInList(BOARD_STATES, true).setAllowInvalid(false).build());

  var pub = ss.insertSheet('공개목록');
  pub.getRange('A1').setFormula("=QUERY('응답'!A:H, \"select A,B,C,D,G,H where F = TRUE order by A desc\", 1)");

  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'onFormSubmit') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('onFormSubmit').forForm(form).onFormSubmit().create();

  var prefilled = form.createResponse().withItemResponse(skill.createResponse('보도자료 작성')).toPrefilledUrl();
  var entry = (prefilled.match(/entry\.\d+/) || [''])[0];
  var out = [
    '머리글 확인: ' + resp.getRange('A1:E1').getValues()[0].join(' / '),
    'formUrl: ' + form.getPublishedUrl(),
    'skillEntry: ' + entry,
    '응답 시트: ' + ss.getUrl(),
    '폼 편집: ' + form.getEditUrl(),
    '다음: 응답 시트 › 파일 › 공유 › 웹에 게시 › 공개목록 · CSV → csvUrl',
  ];
  out.forEach(function (line) { console.log(line); });
}

/** 새 응답이 오면 질문별 답을 모아 스크립트 주인에게 보낸다. */
function onFormSubmit(e) {
  var form = e.source;
  var answers = {};
  var lines = [];
  e.response.getItemResponses().forEach(function (r) {
    var title = r.getItem().getTitle();
    var value = r.getResponse();
    if (Array.isArray(value)) value = value.join(', ');
    answers[title] = String(value);
    lines.push('■ ' + title + '\n' + value);
  });

  var skill = answers['스킬'] || '스킬 미지정';
  var kind = answers['요청 종류'] || '';
  var tail = ['제출 시각: ' + Utilities.formatDate(e.response.getTimestamp(), Session.getScriptTimeZone(), 'yyyy-MM-dd HH:mm')];
  try {
    tail.push('응답 시트: https://docs.google.com/spreadsheets/d/' + form.getDestinationId() + '/edit');
  } catch (err) {
    tail.push('응답 보기: ' + form.getEditUrl() + '#responses');
  }
  tail.push('공개하려면 응답 시트에서 공개 칸에 체크하고 상태·답변을 적으세요.');

  // 함께 받을 주소: 프로젝트 설정 › 스크립트 속성 NOTIFY_CC (쉼표로 여러 개). 코드에는 적지 않는다.
  var cc = PropertiesService.getScriptProperties().getProperty('NOTIFY_CC') || '';
  var mail = {
    to: Session.getEffectiveUser().getEmail(),
    subject: '[스킬 수정요청] ' + skill + (kind ? ' · ' + kind : ''),
    body: lines.join('\n\n') + '\n\n---\n' + tail.join('\n'),
  };
  if (cc) mail.cc = cc;
  MailApp.sendEmail(mail);
}
