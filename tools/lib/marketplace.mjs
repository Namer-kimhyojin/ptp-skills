import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
import { distributable } from './packages.mjs';

// 플러그인마다 plugins/<플러그인 이름>/ 폴더를 따로 둔다.
// 데스크톱 앱(Cowork·Code 탭)은 플러그인 폴더가 따로 있는 형식만 확실히 읽는다.
// 스킬 하나가 플러그인 하나다(이름 = 스킬 이름). 묶음(bundles.yaml)은 그 뒤에 붙는다(지금은 ptp-all만).
export const PLUGINS_DIR = 'plugins';

function skillDescription(s) {
  const title = s.catalog?.title;
  const summary = s.catalog?.summary;
  if (title && summary) return `${title}: ${summary}`;
  return title || summary || s.frontmatter?.description || s.name;
}

export function pluginEntries(bundles, skills) {
  const sorted = [...skills].sort((x, y) => x.name.localeCompare(y.name));
  const ids = new Set(sorted.map(s => s.name));
  const clash = (bundles ?? []).filter(b => ids.has(b.id)).map(b => b.id);
  if (clash.length) throw new Error(`묶음 이름이 스킬 이름과 겹칩니다: ${clash.join(', ')}`);
  const out = sorted.map(s => ({ id: s.name, description: skillDescription(s), skills: [s] }));
  for (const b of bundles ?? []) {
    const picked = b.categories === 'all'
      ? sorted
      : sorted.filter(s => [].concat(b.categories ?? []).includes(s.catalog?.category));
    if (picked.length === 0) continue;
    out.push({ id: b.id, description: b.description, skills: picked });
  }
  return out;
}

export function buildMarketplace(bundles, skills) {
  return {
    name: 'pohang-tp',
    description: '포항테크노파크 업무 스킬 모음',
    owner: { name: '포항테크노파크 업무 스킬 (Namer-kimhyojin)' },
    plugins: pluginEntries(bundles, skills).map(p => ({
      name: p.id,
      description: p.description,
      source: `./${PLUGINS_DIR}/${p.id}`,
    })),
  };
}

export function serializeMarketplace(obj) {
  return JSON.stringify(obj, null, 2) + '\n';
}

// 스킬 하나짜리 플러그인의 버전: catalog 버전 + 내용 해시 8자리 (예: 1.15.3+a1b2c3d4).
// 설치 화면에 스킬 버전이 보이고, 버전을 안 올리고 고쳐도 해시가 바뀌어 업데이트가 잡힌다.
// 묶음(ptp-all)은 버전을 적지 않는다 → Claude Code가 커밋마다 새 버전으로 본다.
export function pluginVersion(id, picked, body) {
  if (picked.length !== 1 || picked[0].name !== id) return null;
  const v = picked[0].catalog?.version;
  if (!v) return null;
  const h = crypto.createHash('sha256');
  for (const rel of [...body.keys()].sort()) {
    h.update(rel); h.update('\0'); h.update(body.get(rel)); h.update('\0');
  }
  return `${v}+${h.digest('hex').slice(0, 8)}`;
}

// 플러그인 폴더에 들어갈 파일: 저장소 기준 경로 → 내용(Buffer)
export function buildPluginFiles(bundles, skills) {
  const files = new Map();
  for (const { id, description, skills: picked } of pluginEntries(bundles, skills)) {
    const base = `${PLUGINS_DIR}/${id}`;
    const body = new Map();
    for (const s of picked) {
      for (const f of distributable(s)) {
        body.set(`${base}/skills/${s.name}/${f}`, fs.readFileSync(path.join(s.dir, f)));
      }
    }
    const manifest = { name: id };
    const version = pluginVersion(id, picked, body);
    if (version) manifest.version = version;
    Object.assign(manifest, { description, author: { name: '포항테크노파크' } });
    files.set(`${base}/.claude-plugin/plugin.json`, Buffer.from(serializeMarketplace(manifest)));
    for (const [rel, data] of body) files.set(rel, data);
  }
  return files;
}

function listFiles(dir, base) {
  if (!fs.existsSync(dir)) return [];
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const rel = `${base}/${e.name}`;
    if (e.isDirectory()) out.push(...listFiles(path.join(dir, e.name), rel));
    else out.push(rel);
  }
  return out;
}

export function writePluginFiles(root, files) {
  fs.rmSync(path.join(root, PLUGINS_DIR), { recursive: true, force: true });
  for (const [rel, data] of files) {
    const abs = path.join(root, rel);
    fs.mkdirSync(path.dirname(abs), { recursive: true });
    fs.writeFileSync(abs, data);
  }
}

// plugins/ 폴더가 만들어야 할 내용과 다르면 true
export function pluginFilesStale(root, files) {
  const actual = listFiles(path.join(root, PLUGINS_DIR), PLUGINS_DIR);
  if (actual.length !== files.size) return true;
  for (const rel of actual) {
    const want = files.get(rel);
    if (!want || !want.equals(fs.readFileSync(path.join(root, rel)))) return true;
  }
  return false;
}

// 플러그인 정보(marketplace.json·plugins 폴더)가 최신이 아닐 때 오류로 셀지 경고로 셀지 정한다.
export function marketplaceStaleResult(stale, warnOnly) {
  if (!stale) return { error: null, warning: null };
  const msg = '플러그인 정보(marketplace.json·plugins 폴더)가 최신이 아닙니다. npm run build 후 커밋하세요';
  return warnOnly ? { error: null, warning: msg } : { error: msg, warning: null };
}
