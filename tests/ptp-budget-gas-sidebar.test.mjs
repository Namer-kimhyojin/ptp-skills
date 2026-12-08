// 구글 시트 입력창(sidebar.html) 스크립트 — 가짜 DOM·google.script.run 으로 돌린다. 값은 모두 가짜.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const HTML = fs.readFileSync(new URL('../skills/ptp-budget/google/sidebar.html', import.meta.url), 'utf8');
const SCRIPT = /<script>([\s\S]*)<\/script>/.exec(HTML)[1];

function world(attrs = { 'data-mode': 'entry' }) {
  const els = {};
  const el = (id) => els[id] || (els[id] = {
    id, value: '', textContent: '', className: '', hidden: /id="(재원칸|이름칸)" hidden/.test(HTML) && (id === '재원칸' || id === '이름칸'),
    options: [], listeners: {},
    set innerHTML(_) { this.options = []; },
    appendChild(o) { this.options.push(o); if (this.options.length === 1) this.value = o.value; },
    addEventListener(t, f) { (this.listeners[t] ||= []).push(f); },
    fire(t) { (this.listeners[t] || []).forEach((f) => f({ preventDefault() {} })); },
    reset() {},
  });
  const calls = [];
  const run = () => {
    const c = { ok: () => {}, fail: () => {} };
    const p = new Proxy({}, {
      get: (_, k) => {
        if (k === 'withSuccessHandler') return (f) => { c.ok = f; return p; };
        if (k === 'withFailureHandler') return (f) => { c.fail = f; return p; };
        return (...args) => { c.fn = k; c.args = args; calls.push(c); };
      },
    });
    return p;
  };
  const ctx = {
    document: {
      body: { getAttribute: (a) => attrs[a] ?? null },
      getElementById: el,
      createElement: () => ({}),
      querySelectorAll: () => [],
    },
    google: { script: { get run() { return run(); } } },
    Number, String, Promise, Array, confirm: () => false, decodeURIComponent,
    FileReader: class { readAsDataURL() { this.result = 'data:text/plain;base64,QQ=='; this.onload(); } },
  };
  vm.createContext(ctx);
  vm.runInContext(SCRIPT, ctx);
  return { el, calls, ctx };
}

const CATS = ['행사 대행', '참여인력 인건비', '회의비'].map((세세목) => ({ 세세목 }));
const BUDGET = { '행사 대행': 50000000, '참여인력 인건비': 30000000, 회의비: 2000000 };
const bal = (s) => ({ budget: BUDGET[s], entered: 0, after: BUDGET[s] });

test('세세목을 빨리 바꿔 답이 늦게 와도 지금 고른 세세목의 잔액만 보인다', () => {
  const w = world();
  const first = w.calls.find((c) => c.fn === 'getFormData');
  first.ok({ cats: CATS, payMethods: ['카드'], funds: ['국비'], needName: false });
  const sel = w.el('세세목');
  sel.value = '참여인력 인건비'; sel.fire('change');
  sel.value = '회의비'; sel.fire('change');
  const asks = w.calls.filter((c) => c.fn === 'previewBalance');
  const last = (s) => asks.filter((c) => c.args[0] === s).at(-1);
  last('회의비').ok(bal('회의비'));                   // 나중 질문의 답이 먼저 오고
  last('참여인력 인건비').ok(bal('참여인력 인건비')); // 앞 질문의 답이 늦게 온다
  assert.match(w.el('bal').textContent, /^예산 2,000,000 /);
});

test('저장을 두 번 눌러도 한 번만 보낸다(파일을 읽는 동안에도)', async () => {
  const w = world();
  w.calls.find((c) => c.fn === 'getFormData').ok({ cats: CATS, payMethods: [], funds: ['국비'], needName: false });
  w.el('files').files = [];
  w.el('f').fire('submit');
  assert.equal(w.el('save').disabled, true); // 파일을 읽기 전에 바로 막는다
  w.el('f').fire('submit');
  await new Promise((r) => setTimeout(r, 0));
  const saves = w.calls.filter((c) => c.fn === 'saveEntry');
  assert.equal(saves.length, 1);
  saves[0].ok({ row: 3, 연번: 2, links: [] });
  assert.equal(w.el('save').disabled, false);
  w.el('f').fire('submit'); // 끝나면 다시 저장할 수 있다
  await new Promise((r) => setTimeout(r, 0));
  assert.equal(w.calls.filter((c) => c.fn === 'saveEntry').length, 2);
});

test('같은 건이 이미 있으면 묻고, 확인하면 forceDup 으로 다시 보낸다', async () => {
  const asked = [];
  const w = world();
  w.ctx.confirm = (t) => { asked.push(t); return true; };
  w.calls.find((c) => c.fn === 'getFormData').ok({ cats: CATS, payMethods: [], funds: ['국비'], needName: false });
  w.el('세세목').value = '회의비'; w.el('금액').value = '84000'; w.el('거래일').value = '2026-03-15'; w.el('지급처').value = '가나식당';
  w.el('files').files = [];
  w.el('f').fire('submit');
  await new Promise((r) => setTimeout(r, 0));
  const first = w.calls.filter((c) => c.fn === 'saveEntry').at(-1);
  first.ok({ needConfirm: true, dup: { row: 3, 연번: 2 } });
  assert.match(asked[0], /같은 지급처·금액·거래일.*2번.*3행/);
  const again = w.calls.filter((c) => c.fn === 'saveEntry').at(-1);
  assert.notEqual(again, first);
  assert.equal(again.args[0].forceDup, true);
});

test('세세목을 고르면 그 잔액이 보인다', () => {
  const w = world();
  w.calls.find((c) => c.fn === 'getFormData').ok({ cats: CATS, payMethods: [], funds: ['국비'], needName: true });
  assert.equal(w.el('이름칸').hidden, false);
  const sel = w.el('세세목');
  sel.value = '회의비'; sel.fire('change');
  w.calls.filter((c) => c.fn === 'previewBalance').at(-1).ok(bal('회의비'));
  assert.match(w.el('bal').textContent, /^예산 2,000,000 · 입력됨 0 · 이 건 후 잔액 2,000,000$/);
});

test('증빙 올리기 창은 고른 집행 건 표시(key)를 함께 보낸다', async () => {
  const key = '["1","회의비"]';
  const w = world({ 'data-mode': 'attach', 'data-row': '2', 'data-key': encodeURIComponent(key) });
  w.el('files').files = [{ name: 'a.pdf', type: 'application/pdf', size: 1 }];
  w.el('f').fire('submit');
  await new Promise((r) => setTimeout(r, 0));
  const call = w.calls.find((x) => x.fn === 'attachToRow');
  assert.deepEqual([call.args[0], call.args[2]], [2, key]);
});

test('증빙 올리기 창: 연번이 새로 매겨지면 다음 올리기는 바뀐 key·행으로 보낸다', async () => {
  const w = world({ 'data-mode': 'attach', 'data-row': '6', 'data-key': encodeURIComponent('["","회의비"]') });
  w.el('files').files = [{ name: 'a.pdf', type: 'application/pdf', size: 1 }];
  w.el('f').fire('submit');
  await new Promise((r) => setTimeout(r, 0));
  w.calls.find((x) => x.fn === 'attachToRow').ok({ row: 7, links: [{ id: 'x', name: 'a' }], key: '["2","회의비"]' });
  w.el('f').fire('submit');
  await new Promise((r) => setTimeout(r, 0));
  const call = w.calls.filter((x) => x.fn === 'attachToRow').at(-1);
  assert.deepEqual([call.args[0], call.args[2]], [7, '["2","회의비"]']);
});

test('증빙 올리기 창: 일부만 올라가면 다시 저장하지 말라는 대신 못 올린 파일만 다시 고르라고 알린다', async () => {
  const w = world({ 'data-mode': 'attach', 'data-row': '2', 'data-key': '' });
  w.el('files').files = [{ name: 'a.pdf', type: 'application/pdf', size: 1 }];
  w.el('f').fire('submit');
  await new Promise((r) => setTimeout(r, 0));
  w.calls.find((x) => x.fn === 'attachToRow').ok({ row: 2, links: [{ id: 'x', name: 'a' }], uploadError: '용량 초과' });
  assert.match(w.el('msg').textContent, /1개.*못 올린 파일만/);
  assert.equal(w.el('msg').className, 'err');
});
