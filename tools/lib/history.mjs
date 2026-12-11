import { execFileSync } from 'node:child_process';

// 이력 화면에 보일 제목을 바꾼 커밋(커밋 기록은 그대로 둔다).
const RETITLED = {
  '4319e839f696b1c154bee3197bec28fbd63d8850': 'feat(ptp-contract-guide): 실무 기준 현행화 (1.11.0)',
};

// formerNames: 이름을 바꾼 스킬의 예전 폴더 이름. 예전 이력도 함께 보여 준다.
export function skillHistory(rootDir, name, formerNames = []) {
  let out;
  const paths = [name, ...formerNames].map(n => `skills/${n}`);
  try {
    out = execFileSync('git', ['log', '--format=%H%x09%cs%x09%s', '--', ...paths], {
      cwd: rootDir, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'],
    });
  } catch {
    return [];
  }
  return out.split('\n').filter(Boolean).map(line => {
    const [hash, date, ...rest] = line.split('\t');
    return { date, subject: RETITLED[hash] ?? rest.join('\t') };
  });
}
