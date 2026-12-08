// 스킬 수정요청 게시판: 공개 CSV 읽기, 폼 링크, 메일 알림 스크립트를 확인한다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseCsv, normDate, toItems, formLink, feedbackReady, validHeader, resolveSkill, STATUSES } from '../site/src/lib/feedback.js';

const CFG = { formUrl: 'https://docs.google.com/forms/d/e/X/viewform', skillEntry: 'entry.1', csvUrl: 'c' };
const HEAD = ['시각', '스킬', '종류', '내용', '상태', '답변'];

test('CSV: 쉼표·큰따옴표·줄바꿈이 든 칸, CRLF, 끝 빈 줄', () => {
  assert.deepEqual(parseCsv('a,"b,c","d ""q"""\r\n"x\ny",z\n'), [['a', 'b,c', 'd "q"'], ['x\ny', 'z']]);
  assert.deepEqual(parseCsv(''), []);
  assert.deepEqual(parseCsv('a,,b\r\n\r\n'), [['a', '', 'b']]);
});

test('시각 표기: 한국어·영어·ISO 모두 YYYY-MM-DD', () => {
  assert.equal(normDate('2026. 12. 8 오후 3:12:05'), '2026-12-08');
  assert.equal(normDate('12/8/2026 15:12:05'), '2026-12-08');
  assert.equal(normDate('2026-12-08 10:00:00'), '2026-12-08');
  assert.equal(normDate('알 수 없음'), '알 수 없음');
});

test('목록: 머리글·내용 빈 행 버리고, 상태 빈칸은 접수', () => {
  const items = toItems([
    HEAD,
    ['2026. 12. 8 오후 3:12:05', 'ptp-press', '고쳐 주세요', '본문', '', ''],
    ['2026. 12. 7', 'x', '바꿔 주세요', '', '반영', ''],
    ['2026. 12. 6', ' 직접 쓴 이름 ', '추가해 주세요', '  둘째  ', '반영', '고쳤습니다'],
  ]);
  assert.equal(items.length, 2);
  assert.deepEqual(items[0], { date: '2026-12-08', skill: 'ptp-press', kind: '고쳐 주세요', body: '본문', status: '접수', reply: '' });
  assert.deepEqual(items[1], { date: '2026-12-06', skill: '직접 쓴 이름', kind: '추가해 주세요', body: '둘째', status: '반영', reply: '고쳤습니다' });
});

test('목록: 열이 모자란 행도 깨지지 않음', () => {
  assert.deepEqual(toItems([HEAD, ['2026-12-08', 'ptp-press', '고쳐 주세요', '본문']])[0].reply, '');
});

test('폼 링크: 스킬 이름 미리 채우기', () => {
  assert.equal(formLink('ptp-press', CFG), 'https://docs.google.com/forms/d/e/X/viewform?usp=pp_url&entry.1=ptp-press');
  assert.equal(formLink('', CFG), CFG.formUrl);
  assert.equal(formLink('보도 자료', CFG), `${CFG.formUrl}?usp=pp_url&entry.1=${encodeURIComponent('보도 자료')}`);
});

test('설정이 비면 준비 안 됨', () => {
  assert.equal(feedbackReady({ formUrl: '', skillEntry: '', csvUrl: '' }), false);
  assert.equal(feedbackReady({ ...CFG, csvUrl: '' }), false);
  assert.equal(feedbackReady(CFG), true);
});

test('상태 목록', () => {
  assert.deepEqual(STATUSES, ['접수', '검토 중', '반영', '보류']);
});

test('메일 알림 스크립트: 받는 주소를 코드에 적지 않고 폼 주인에게 보냄', async () => {
  const { readFileSync } = await import('node:fs');
  const gs = readFileSync(new URL('../docs/feedback-board/notify.gs', import.meta.url), 'utf8');
  assert.doesNotMatch(gs, /[\w.+-]+@[\w-]+\.[\w.]+/, '이메일 주소가 들어 있으면 안 됩니다');
  for (const s of ['function onFormSubmit(e)', 'function setupTrigger()', 'MailApp.sendEmail', 'Session.getEffectiveUser()', '[스킬 수정요청]']) {
    assert.ok(gs.includes(s), `${s} 없음`);
  }
});

test('머리글 확인: 열이 밀리거나(이메일 수집) HTML이 오면 목록을 그리지 않음', () => {
  assert.equal(validHeader([['타임스탬프', '스킬', '요청 종류', '내용', '상태', '답변']]), true);
  assert.equal(validHeader([['타임스탬프', '스킬', '요청 종류', '요청 내용', '상태', '답변']]), true, '질문 제목을 바꿔도 통과');
  assert.equal(validHeader([['\uFEFF타임스탬프', '스킬', '종류', '내용']]), true);
  assert.equal(validHeader([['타임스탬프', '이메일 주소', '스킬', '요청 종류', '상태', '답변']]), false);
  assert.equal(validHeader(parseCsv('<!DOCTYPE html><html><body>로그인</body></html>')), false);
  assert.equal(validHeader([]), false);
});

test('한 번에 만들기 스크립트: 이메일 주소 없음, 폼·시트·트리거·메일 모두 포함', async () => {
  const { readFileSync } = await import('node:fs');
  const gs = readFileSync(new URL('../docs/feedback-board/create.gs', import.meta.url), 'utf8');
  assert.doesNotMatch(gs, /[\w.+-]+@[\w-]+\.[\w.]+/, '이메일 주소가 들어 있으면 안 됩니다');
  for (const s of ['function createBoard()', 'function onFormSubmit(e)', "setTitle('스킬')", "setTitle('요청 종류')", "setTitle('내용')", 'setCollectEmail(false)', 'requireCheckbox()', 'select A,B,C,D,G,H where F = TRUE', 'MailApp.sendEmail', 'Session.getEffectiveUser()', "getProperty('NOTIFY_CC')"]) {
    assert.ok(gs.includes(s), `${s} 없음`);
  }
});

test('스킬 칸: 폴더 이름·한글 제목·제목(이름) 모두 알아봄', () => {
  const titles = { 'ptp-press': '보도자료 작성', 'ptp-sns': 'SNS 홍보물 제작·게시' };
  assert.equal(resolveSkill('ptp-press', titles), 'ptp-press');
  assert.equal(resolveSkill('보도자료 작성', titles), 'ptp-press');
  assert.equal(resolveSkill(' 보도자료작성 ', titles), 'ptp-press');
  assert.equal(resolveSkill('보도자료 작성 (ptp-press)', titles), 'ptp-press');
  assert.equal(resolveSkill('PTP-SNS', titles), 'ptp-sns');
  assert.equal(resolveSkill('새 스킬', titles), '');
  assert.equal(resolveSkill('', titles), '');
});

test('한 번에 만들기 스크립트: 스킬 드롭다운 보기에 사이트 스킬 제목이 모두 있음', async () => {
  const { readFileSync } = await import('node:fs');
  const { loadSkills } = await import('../tools/lib/skills.mjs');
  const { fileURLToPath } = await import('node:url');
  const gs = readFileSync(new URL('../docs/feedback-board/create.gs', import.meta.url), 'utf8');
  for (const s of loadSkills(fileURLToPath(new URL('..', import.meta.url)))) assert.ok(gs.includes(`'${s.catalog.title}'`), `BOARD_SKILLS에 ${s.catalog.title} 없음`);
});
