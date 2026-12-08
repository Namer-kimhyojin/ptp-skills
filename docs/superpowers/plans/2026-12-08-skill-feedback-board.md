# 스킬 수정요청 게시판 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 계정 없이 구글 폼으로 스킬 수정요청을 받고, 새 의견은 폼 주인 메일로, 승인된 의견은 사이트 `/feedback/`에 보이게 한다.

**Architecture:** 쓰기는 구글 폼(스킬 이름 미리 채운 링크). 응답 시트의 `공개목록` 탭(QUERY)을 CSV로 웹 게시하고, 사이트가 브라우저에서 읽어 카드로 그린다. 메일은 폼에 붙인 Apps Script 제출 트리거.

**Tech Stack:** Astro 7 정적 사이트, 브라우저 JS, node:test, Google Apps Script(FormApp/MailApp)

**Spec:** `docs/superpowers/specs/2026-12-08-skill-feedback-board-design.md`

## Global Constraints
- 외부 라이브러리 추가 금지 (CSV 파서 직접 작성)
- 저장소에 이메일 주소·폼 응답 내용을 넣지 않음 (`npm run check` 개인정보 점검 통과)
- 사이트 내부 링크는 `url()`로 (site-tests: 루트 링크는 `/ptp-skills/` 아래)
- 글 내용은 `textContent`로만 DOM에 넣음
- 설정 3개가 비어 있으면 쓰기 버튼 숨김 + `/feedback/`에 "준비 중"
- 공개 CSV 열 순서(고정): 시각, 스킬, 요청 종류, 내용, 상태, 답변 — 1행은 머리글

## Review Focus
- 내용 안 쉼표·큰따옴표·줄바꿈 → 한 칸으로 읽힘 (Task 1 테스트)
- 시트 시각 표기가 `2026. 12. 8 오후 3:12:05`(한국어)·`12/8/2026 15:12:05`(영어) → 둘 다 `2026-12-08` (Task 1 테스트)
- 상태 칸 비어 있음 → `접수` (Task 1 테스트)
- 목록에 없는 스킬 이름(직접 입력) → 거르기에서 `기타` (Task 1 테스트)
- 내용이 빈 행·CRLF 줄끝·끝 빈 줄 → 무시/정상 처리 (Task 1 테스트)

---

### Task 1: 설정·CSV 파서·폼 링크

**Files:**
- Create: `site/src/lib/feedback.js` (브라우저·node 공용, import 없음)
- Test: `tests/feedback.test.mjs`

**Interfaces:**
- Produces:
  - `FEEDBACK = { formUrl: '', skillEntry: '', csvUrl: '' }` — 맨 위 설정(담당 부서가 채움). `formUrl`은 `.../viewform` 주소, `skillEntry`는 `entry.123456789`
  - `feedbackReady(cfg = FEEDBACK) -> boolean` — formUrl·skillEntry·csvUrl 모두 있으면 true
  - `formLink(skillName = '', cfg = FEEDBACK) -> string` — 이름 있으면 `?usp=pp_url&<entry>=<encoded>` 붙임
  - `parseCsv(text: string) -> string[][]`
  - `toItems(rows: string[][]) -> Item[]` — 1행 버림, 내용 빈 행 버림, 최신순 유지. `Item = { date, skill, kind, body, status, reply }`
  - `normDate(s: string) -> string` (`YYYY-MM-DD` 또는 원문 그대로)
  - `STATUSES = ['접수', '검토 중', '반영', '보류']`

- [ ] **Step 1: 실패하는 테스트 작성** — `tests/feedback.test.mjs`
  - `parseCsv('a,"b,c","d ""q"""\r\n"x\ny",z\n')` → `[['a','b,c','d "q"'],['x\ny','z']]`
  - `normDate('2026. 12. 8 오후 3:12:05')` → `'2026-12-08'`, `normDate('12/8/2026 15:12:05')` → `'2026-12-08'`, `normDate('2026-12-08 10:00:00')` → `'2026-12-08'`
  - `toItems([['시각','스킬','종류','내용','상태','답변'],['2026. 12. 8 오후 3:12:05','ptp-press','고쳐 주세요','본문','',''],['2026. 12. 7','x','바꿔 주세요','','반영','']])` → 1건, `status: '접수'`, `date: '2026-12-08'`
  - `formLink('ptp-press', {formUrl:'https://docs.google.com/forms/d/e/X/viewform', skillEntry:'entry.1', csvUrl:'c'})` → `'https://docs.google.com/forms/d/e/X/viewform?usp=pp_url&entry.1=ptp-press'`; 이름 없으면 formUrl 그대로
  - `feedbackReady({formUrl:'', skillEntry:'', csvUrl:''})` → false
- [ ] **Step 2:** `npm test` → feedback 테스트 FAIL(모듈 없음)
- [ ] **Step 3:** `site/src/lib/feedback.js` 구현 (CSV: 문자 단위 상태기계, `""`→`"`, 따옴표 안 줄바꿈 유지, CRLF 처리, 끝 빈 행 버림)
- [ ] **Step 4:** `npm test` → 모두 PASS
- [ ] **Step 5:** 커밋 `feat(site): 수정요청 설정과 CSV 읽기 도우미`

### Task 2: `/feedback/` 화면·스킬 화면 칸·메뉴

**Files:**
- Create: `site/src/pages/feedback.astro`, `site/src/components/FeedbackLinks.astro`
- Modify: `site/src/layouts/Base.astro` (nav에 `{ key: 'feedback', href: url('feedback/'), label: '수정요청' }`, 참여하기 앞), `site/src/pages/skills/[name].astro` (GitHub 칸 앞에 `<FeedbackLinks skill={skill} />`), `site/src/pages/contribute.astro` (계정 없음 안내 → `/feedback/` 링크), `site/src/styles/global.css` (목록·거르기 소량)
- Test: `site-tests/site-links.test.mjs`

**Interfaces:**
- Consumes: Task 1 전부, `site.js`의 `url`, `skills`, `skillUrl`, `formatDate`
- 화면 규칙
  - `feedback.astro`: 제목 "스킬 수정요청", 안내 1줄, "수정요청 쓰기" 버튼(`formLink()`), 거르기(스킬 select: 전체 + 스킬 제목 가나다순 + 기타 / 상태 select: 전체 + STATUSES), 목록 `<ul data-fb-list>`, 상태 문구 `aria-live`
  - 스킬 이름→제목 맵은 빌드 때 `data-skills` JSON 속성으로 넘김
  - `?skill=` 주소값으로 처음 거르기 설정, 거르기 바꾸면 `history.replaceState`
  - 카드: 스킬 제목(스킬 화면 링크, 모르는 이름은 원문 텍스트) · 종류 · 상태 표 · 날짜 · 내용(`white-space: pre-line`) · 답변 있으면 "담당 부서 답변"
  - `feedbackReady()` false → 버튼·거르기 숨기고 "수정요청 게시판을 준비하고 있습니다." 표시
  - fetch 실패 → "목록을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요." (쓰기 버튼은 남김)
  - 0건 → "아직 공개된 수정요청이 없습니다."
  - `FeedbackLinks.astro`: 준비 안 됐으면 아무것도 안 그림. 됐으면 `<section class="block">` 제목 "수정요청", "이 스킬 수정요청 쓰기"(`formLink(skill.name)`, 새 탭) · "이 스킬 요청 보기"(`url('feedback/?skill=' + name)`)

- [ ] **Step 1:** site-tests의 필요한 페이지 목록에 `'feedback/index.html'` 추가
- [ ] **Step 2:** `npm run build && npm run test:site` → FAIL(feedback 없음)
- [ ] **Step 3:** 위 파일 구현
- [ ] **Step 4:** `npm run build && npm run test:site` → PASS
- [ ] **Step 5:** `npm run dev` 뒤 브라우저 확인: 설정 빈 상태 "준비 중", 임시 CSV(`site/public/` 아닌 dev 전용 값으로 설정 잠시 채움)로 카드·거르기·`?skill=` 동작, 모바일 폭 — 확인 후 설정 원복
- [ ] **Step 6:** 커밋 `feat(site): 스킬 수정요청 게시판 화면`

### Task 3: 메일 알림 스크립트·설치 안내서

**Files:**
- Create: `docs/feedback-board/notify.gs`, `docs/feedback-board/setup.md`
- Test: `tests/feedback.test.mjs` (notify.gs에 `@`가 들어간 주소 없음, `onFormSubmit`·`MailApp.sendEmail`·`Session.getEffectiveUser` 포함)

**Interfaces:**
- `notify.gs`: `onFormSubmit(e)` — `e.response.getItemResponses()`로 질문 제목:답 수집, 제목 `[스킬 수정요청] <스킬> · <요청 종류>`, 본문 = 질문별 줄 + 제출 시각 + 응답 시트 링크(연결돼 있으면 `FormApp.getActiveForm().getDestinationId()`), 받는 사람 `Session.getEffectiveUser().getEmail()`. `setupTrigger()` — 기존 같은 트리거 지우고 `ScriptApp.newTrigger('onFormSubmit').forForm(FormApp.getActiveForm()).onFormSubmit().create()`
- `setup.md` 순서: ① 폼 만들기(질문 4개·설정, spec 표 그대로) ② 응답 탭 › 시트에 연결 ③ 폼 `⋮ › 스크립트 편집기` → notify.gs 붙여넣기 → `setupTrigger` 실행 → 권한 허용 → 시험 제출로 메일 확인 ④ 응답 시트에 `공개`·`상태`·`답변` 열(F·G·H)과 `공개목록` 탭 QUERY ⑤ `파일 › 공유 › 웹에 게시` → `공개목록` 탭·CSV ⑥ 미리 채운 링크로 entry 번호 찾기 ⑦ `site/src/lib/feedback.js`의 3값 채워 PR (또는 Claude에게 값 전달)

- [ ] **Step 1:** 테스트 추가 → `npm test` FAIL
- [ ] **Step 2:** 두 파일 작성
- [ ] **Step 3:** `npm test` · `npm run check` PASS
- [ ] **Step 4:** 커밋 `docs: 수정요청 폼 메일 알림과 설치 안내`

### Task 4: PR

- [ ] `npm ci && npm run build:data && npm test && npm run check && npm run build && npm run test:site` 전부 통과
- [ ] 저장소 로컬 커밋 이름 `Namer-kimhyojin <Namer-kimhyojin@users.noreply.github.com>` 확인 → push → PR → `check` 통과 후 병합
