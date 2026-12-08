// 빌드된 사이트(dist) 점검. `npm run build` 뒤에 실행한다. dist가 없으면 실패한다.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const dist = path.resolve('dist');
const BASE = '/ptp-skills/';
const skill = 'ptp-press';

function htmlFiles(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...htmlFiles(p));
    else if (e.name.endsWith('.html')) out.push(p);
  }
  return out;
}

test('dist 폴더가 있다 (먼저 npm run build)', () => {
  assert.ok(fs.existsSync(dist), 'dist가 없습니다. npm run build를 먼저 실행하세요.');
});

test('필요한 페이지와 검색 색인이 있다', () => {
  for (const f of [
    'index.html',
    `skills/${skill}/index.html`,
    'install/index.html',
    'contribute/index.html',
    'feedback/index.html',
    'categories/cat-1/index.html',
    'pagefind/pagefind.js',
    `downloads/${skill}.zip`,
    `downloads/${skill}-gemini.zip`,
  ]) {
    assert.ok(fs.existsSync(path.join(dist, f)), `${f} 없음`);
  }
});

test('사이트 루트(/)로 시작하는 링크는 모두 /ptp-skills/ 아래에 있다', () => {
  const files = htmlFiles(dist);
  assert.ok(files.length > 0, 'HTML 파일이 없습니다');
  const bad = [];
  for (const f of files) {
    const html = fs.readFileSync(f, 'utf8');
    for (const m of html.matchAll(/\b(?:href|src)="(\/[^"]*)"/g)) {
      if (!m[1].startsWith(BASE) || m[1].startsWith(`${BASE}/`)) {
        bad.push(`${path.relative(dist, f)}: ${m[0]}`);
      }
    }
  }
  assert.deepEqual(bad, []);
});

test('상세 페이지에 전체 파일 zip과 Gemini용 zip 링크가 있다', () => {
  const html = fs.readFileSync(path.join(dist, 'skills', skill, 'index.html'), 'utf8');
  assert.ok(html.includes(`href="${BASE}downloads/${skill}.zip"`), 'Claude zip 링크 없음');
  assert.ok(html.includes(`href="${BASE}downloads/${skill}-gemini.zip"`), 'Gemini zip 링크 없음');
  assert.ok(html.includes('data-pagefind-body'), '검색 색인 표시 없음');
});

test('홈과 분류 페이지에 AI 필터와 카드 지원 수준 속성이 있다', () => {
  for (const f of ['index.html', 'categories/cat-1/index.html']) {
    const html = fs.readFileSync(path.join(dist, f), 'utf8');
    assert.ok(html.includes('data-ai-filter'), `${f}: AI 필터 없음`);
    assert.match(html, /data-card[^>]*data-gemini="(full|partial|none)"/, `${f}: 카드 지원 수준 속성 없음`);
  }
});

test('상세 페이지가 분류 페이지로 연결되고 결과물을 보여 준다', () => {
  const html = fs.readFileSync(path.join(dist, 'skills', skill, 'index.html'), 'utf8');
  assert.ok(html.includes(`href="${BASE}categories/cat-1/"`), '분류 페이지 링크 없음');
  assert.ok(html.includes('결과물'), '결과물 표시 없음');
});

test('수정요청 화면이 메뉴에 있고 설정이 비면 준비 중 안내를 보여 준다', () => {
  const home = fs.readFileSync(path.join(dist, 'index.html'), 'utf8');
  assert.ok(home.includes(`href="${BASE}feedback/"`), '메뉴에 수정요청 링크 없음');
  const html = fs.readFileSync(path.join(dist, 'feedback', 'index.html'), 'utf8');
  assert.ok(html.includes('data-fb-root'), '게시판 영역 없음');
  assert.ok(html.includes('data-skills='), '스킬 이름표 없음');
});

test('설치 안내에 catalog의 스킬이 모두, 현재 버전으로 나온다', () => {
  const data = JSON.parse(fs.readFileSync(path.resolve('site/src/data/skills.json'), 'utf8'));
  const html = fs.readFileSync(path.join(dist, 'install', 'index.html'), 'utf8');
  assert.ok(html.includes(`현재 스킬 ${data.skills.length}종`), '스킬 수 표시 없음');
  for (const s of data.skills) {
    assert.ok(html.includes(`href="${BASE}skills/${s.name}/#install"`), `${s.name} 설치 링크 없음`);
    assert.ok(html.includes(`v${s.catalog.version}`), `${s.name} 버전 v${s.catalog.version} 없음`);
  }
  // 저장소에 없는 스킬 링크가 남아 있지 않다
  const names = new Set(data.skills.map(s => s.name));
  for (const m of html.matchAll(new RegExp(`href="${BASE}skills/([^/"]+)/`, 'g'))) {
    assert.ok(names.has(m[1]), `없는 스킬 링크: ${m[1]}`);
  }
});

test('설치 안내에 스킬마다 개별 플러그인 설치 명령이 있고, 없어진 묶음은 없다', () => {
  const data = JSON.parse(fs.readFileSync(path.resolve('site/src/data/skills.json'), 'utf8'));
  const mp = JSON.parse(fs.readFileSync(path.resolve('.claude-plugin/marketplace.json'), 'utf8'));
  const html = fs.readFileSync(path.join(dist, 'install', 'index.html'), 'utf8');
  const names = mp.plugins.map(p => p.name);
  for (const s of data.skills) {
    assert.ok(names.includes(s.name), `marketplace에 ${s.name} 플러그인 없음`);
    assert.ok(html.includes(`/plugin install ${s.name}@pohang-tp`), `${s.name} 설치 명령 없음`);
  }
  for (const b of data.bundles) assert.ok(html.includes(`/plugin install ${b.id}@pohang-tp`), `${b.id} 설치 명령 없음`);
  for (const m of html.matchAll(/\/plugin install ([a-z0-9-]+)@pohang-tp/g)) {
    assert.ok(names.includes(m[1]), `marketplace에 없는 플러그인 명령: ${m[1]}`);
  }
});
