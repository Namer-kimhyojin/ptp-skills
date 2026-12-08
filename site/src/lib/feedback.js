// 스킬 수정요청 게시판 도우미. 브라우저와 node 테스트가 함께 쓰므로 import 하지 않는다.
// 쓰기는 구글 폼, 목록은 응답 시트의 '공개목록' 탭을 CSV로 웹에 게시한 것을 읽는다.
// 설정 방법: docs/feedback-board/setup.md

/** 담당 부서가 채우는 값. 셋 다 있어야 게시판이 열린다. */
export const FEEDBACK = {
  // 구글 폼 응답 주소 (…/viewform 으로 끝남)
  formUrl: 'https://docs.google.com/forms/d/e/1FAIpQLSfJzi0Nz1QGiMmBkGCzqfDtLUWzJRMX7g8XnSNtAYderUdCOQ/viewform',
  // 폼 '스킬' 질문의 칸 이름 (미리 채운 링크에서 확인, 예: entry.123456789)
  skillEntry: 'entry.419923753',
  // '공개목록' 탭을 '웹에 게시 › CSV'로 공개한 주소
  csvUrl: 'https://docs.google.com/spreadsheets/d/e/2PACX-1vSi06wv3JkohWa6z7_PuxxFE_H1NPIQSi11jBWezPfgNFvCAw3pgtmtayq9ARDo9wENTmDGYhkke77_/pub?gid=1757221936&single=true&output=csv',
};

export const STATUSES = ['접수', '검토 중', '반영', '보류'];

export function feedbackReady(cfg = FEEDBACK) {
  return Boolean(cfg.formUrl && cfg.skillEntry && cfg.csvUrl);
}

/** 폼 링크. 스킬 이름을 주면 '스킬' 칸을 미리 채운다. */
export function formLink(skillName = '', cfg = FEEDBACK) {
  if (!skillName) return cfg.formUrl;
  const sep = cfg.formUrl.includes('?') ? '&' : '?';
  return `${cfg.formUrl}${sep}usp=pp_url&${cfg.skillEntry}=${encodeURIComponent(skillName)}`;
}

/** CSV 글 → 행 배열. 따옴표 안 쉼표·줄바꿈·"" 처리, 빈 행은 버린다. */
export function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;
  const s = String(text);
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (quoted) {
      if (ch === '"') {
        if (s[i + 1] === '"') { cell += '"'; i++; }
        else quoted = false;
      } else cell += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ',') { row.push(cell); cell = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && s[i + 1] === '\n') i++;
      row.push(cell); cell = '';
      rows.push(row); row = [];
    } else cell += ch;
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  return rows.filter(r => r.some(c => c !== ''));
}

/**
 * 스킬 칸 글 → 스킬 폴더 이름. 'ptp-press'·'보도자료 작성'·'보도자료 작성 (ptp-press)' 모두 알아본다.
 * titles = { 폴더 이름: 한글 제목 }. 모르면 ''.
 */
export function resolveSkill(text, titles) {
  const t = String(text ?? '').trim();
  if (!t) return '';
  if (Object.hasOwn(titles, t)) return t;
  const m = t.match(/\(([\w-]+)\)\s*$/);
  if (m && Object.hasOwn(titles, m[1])) return m[1];
  const key = s => String(s).replace(/\s+/g, '').toLowerCase();
  const k = key(t);
  return Object.keys(titles).find(n => key(n) === k || key(titles[n]) === k) ?? '';
}

const pad = n => String(n).padStart(2, '0');

/** 시트 시각 표기 → 'YYYY-MM-DD'. 한국어(연. 월. 일)·미국(월/일/연) 로케일 기준. 모르는 표기는 그대로 둔다. */
export function normDate(s) {
  const t = String(s).trim();
  let m = t.match(/^(\d{4})\D+(\d{1,2})\D+(\d{1,2})/);
  if (m) return `${m[1]}-${pad(m[2])}-${pad(m[3])}`;
  m = t.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/);
  if (m) return `${m[3]}-${pad(m[1])}-${pad(m[2])}`;
  return t;
}

/**
 * 1행 머리글이 질문 순서(스킬·요청 종류·내용)와 맞는지. 이메일 수집으로 열이 밀렸거나 CSV가 아닌 응답이면 false.
 * B열 '스킬'은 그대로 확인하고(이메일 열 끼어듦 방지), C·D열은 '종류'·'내용'이 들어 있으면 된다
 * (폼에서 질문 제목을 '요청 내용'처럼 바꿔도 목록이 뜨도록).
 */
export function validHeader(rows) {
  const h = (rows[0] ?? []).map(c => String(c).replace(/^\uFEFF/, '').trim());
  return h[1] === '스킬' && (h[2] ?? '').includes('종류') && (h[3] ?? '').includes('내용');
}

/** 공개목록 CSV 행 → 카드 항목. 열 순서: 시각, 스킬, 요청 종류, 내용, 상태, 답변. 1행은 머리글. */
export function toItems(rows) {
  return rows.slice(1)
    .map(r => {
      const [date = '', skill = '', kind = '', body = '', status = '', reply = ''] = r.map(c => String(c).trim());
      return { date: normDate(date), skill, kind, body, status: status || STATUSES[0], reply };
    })
    .filter(item => item.body);
}
