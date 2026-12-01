// ptp-deck: assets/deck.css·deck.js가 SKILL.md의 CSS·JS 블록과 같은지 확인한다.
// 스킬은 코드 실행이 되면 이 파일을 넣고, 안 되면 SKILL.md 블록을 옮겨 적으므로 둘이 어긋나면 안 된다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const dir = new URL('../skills/ptp-deck/', import.meta.url);
const read = (p) => readFileSync(new URL(p, dir), 'utf8').replace(/\r\n/g, '\n');
const skill = read('SKILL.md');

function block(head, lang) {
  const i = skill.indexOf(head);
  assert.ok(i >= 0, `SKILL.md에 "${head}" 제목이 있어야 합니다`);
  const a = skill.indexOf('\n', skill.indexOf('```' + lang, i)) + 1;
  return skill.slice(a, skill.indexOf('```', a));
}

test('assets/deck.css가 SKILL.md의 CSS 블록과 같다', () => {
  assert.equal(read('assets/deck.css'), block('### CSS (', 'css'));
});

test('assets/deck.js가 SKILL.md의 JS 블록과 같다', () => {
  assert.equal(read('assets/deck.js'), block('### JS (', 'js'));
});

test('덱 틀에 CSS·JS 자리표시가 있다', () => {
  assert.ok(skill.includes('<style>/*DECK_CSS*/</style>'));
  assert.ok(skill.includes('<script>/*DECK_JS*/</script>'));
});

test('발표 배율은 숨겨질 수 있는 쪽이 아니라 측정 상자(pageSize)로 잰다', () => {
  // 발표 중에는 지금 쪽 말고는 display:none이라 크기가 0으로 재진다. 첫 쪽을 재면 2쪽 이후에서 전체 화면 배율이 깨진다.
  const js = read('assets/deck.js');
  assert.ok(js.includes('function pageSize()'), 'pageSize 함수가 있어야 합니다');
  assert.ok(!/wraps\[0\]\.firstElementChild\s*,\s*W\s*=/.test(js), 'fit이 첫 쪽 크기로 배율을 재면 안 됩니다');
  assert.ok(js.includes('if(!isFinite(sc)||sc<=0)return;'), '잘못된 배율을 적용하지 않아야 합니다');
});
