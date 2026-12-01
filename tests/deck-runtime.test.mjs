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
