/**
 * 스킬 수정요청 폼 → 새 의견 메일 알림
 *
 * 붙이는 곳: 구글 폼 편집 화면 › ⋮ › Apps Script (화면에 따라 '스크립트 편집기')
 * 처음 한 번: 위쪽 함수 목록에서 setupTrigger 를 고르고 실행 → 권한 허용
 * 받는 사람: 이 스크립트를 실행한 계정(폼 주인) + 스크립트 속성 NOTIFY_CC(선택). 주소를 코드에 적지 않는다.
 * 안내: docs/feedback-board/setup.md
 */

/** 폼 제출 트리거를 한 번만 등록한다. 여러 번 실행해도 트리거는 하나다. */
function setupTrigger() {
  var form = FormApp.getActiveForm();
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'onFormSubmit') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('onFormSubmit').forForm(form).onFormSubmit().create();
  Logger.log('등록 완료: 새 수정요청이 오면 ' + Session.getEffectiveUser().getEmail() + ' 으로 메일을 보냅니다.');
}

/** 새 응답이 오면 질문별 답을 모아 폼 주인에게 보낸다. */
function onFormSubmit(e) {
  var form = FormApp.getActiveForm();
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
  var subject = '[스킬 수정요청] ' + skill + (kind ? ' · ' + kind : '');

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
    subject: subject,
    body: lines.join('\n\n') + '\n\n---\n' + tail.join('\n'),
  };
  if (cc) mail.cc = cc;
  MailApp.sendEmail(mail);
}
