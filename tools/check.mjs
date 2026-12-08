import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadSkills, loadCategories, loadBundles, findForbiddenFiles } from './lib/skills.mjs';
import { buildMarketplace, serializeMarketplace, marketplaceStaleResult, buildPluginFiles, pluginFilesStale } from './lib/marketplace.mjs';
import { validateSkill } from './lib/validate.mjs';
import { scanFileForPII, maskMatch } from './lib/pii.mjs';

const MB = 1024 * 1024;
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const categories = loadCategories(root);
const skills = loadSkills(root);
const errors = [];
const warnings = [];

for (const s of skills) {
  errors.push(...validateSkill(s, categories));
  for (const f of findForbiddenFiles(s.files)) {
    errors.push(`skills/${s.name}/${f}: 배포에 넣을 수 없는 파일입니다`);
  }
  let total = 0;
  for (const f of s.files) {
    const abs = path.join(s.dir, f);
    total += fs.statSync(abs).size;
    let hits = [];
    try {
      hits = scanFileForPII(abs);
    } catch (e) {
      if (e.code !== 'ZIP_UNREADABLE') throw e;
      errors.push(`skills/${s.name}/${f}: ${e.message}`);
    }
    for (const hit of hits) {
      errors.push(`skills/${s.name}/${f}: 개인정보로 보이는 ${hit.type}이(가) 있습니다 (${maskMatch(hit)})`);
    }
  }
  const mb = (total / MB).toFixed(1);
  if (total > 50 * MB) errors.push(`skills/${s.name}/: 전체 크기가 ${mb}MB로 50MB를 넘습니다`);
  else if (total > 10 * MB) warnings.push(`skills/${s.name}/: 전체 크기가 ${mb}MB로 10MB를 넘습니다`);
}

const mpPath = path.join(root, '.claude-plugin', 'marketplace.json');
const bundles = loadBundles(root);
const expected = serializeMarketplace(buildMarketplace(bundles, skills));
const actual = fs.existsSync(mpPath) ? fs.readFileSync(mpPath, 'utf8').replace(/\r\n/g, '\n') : null;
const stale = actual !== expected || pluginFilesStale(root, buildPluginFiles(bundles, skills));
const mp = marketplaceStaleResult(stale, process.argv.includes('--marketplace-warn-only'));
if (mp.error) errors.push(mp.error);
if (mp.warning) {
  warnings.push(mp.warning);
  if (process.env.GITHUB_ACTIONS) console.log('::warning::플러그인 정보(marketplace.json·plugins 폴더)가 최신이 아닙니다. 병합 후 관리자가 갱신합니다');
}

for (const w of warnings) console.warn(`경고: ${w}`);
if (errors.length) {
  console.error(`점검 실패: 오류 ${errors.length}건`);
  for (const e of errors) console.error(` - ${e}`);
  process.exit(1);
}
console.log(`점검 통과: 스킬 ${skills.length}개`);
