# ptp-budget 구글 시트판 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 사업계획서로 구글 시트용 현황 파일 + 시트 메뉴 스크립트(1파일)를 만들고, 담당자가 시트 안 `사업비` 메뉴로 집행 건·증빙(구글 드라이브)을 처리하게 한다.

**Architecture:** 순수 로직(`google/lib.js`)과 구글 호출(`google/gas.js`)·화면(`google/sidebar.html`)을 나누고, 파이썬 번들러가 셋을 `사업비메뉴.gs` 한 파일로 묶는다. 순수 로직은 node `vm`으로 테스트, 구글 호출은 가짜 객체 테스트 + 사용자 계정 실제 확인. 파이썬 `init_workbook.py create --google`이 구글용 xlsx·스크립트·설치 안내를 낸다.

**Tech Stack:** Python 3(표준 라이브러리, 기존 xlsx_io), Google Apps Script(V8, 전역 함수), node 22 `node:test` + `node:vm`

**Spec:** docs/superpowers/specs/2026-12-08-ptp-budget-google-sheets-design.md

## Global Constraints
- 공개 저장소: 실제 사업명·금액·업체·사람 이름·이메일 금지. 테스트·문서 값은 가짜(`OO 지원 사업`, `가나식당`, `담당자A`)
- 파일 삭제 금지 — 짝 없는 증빙은 `증빙/_미등록/`으로 이동, 바꾼 내역은 `정리기록` 시트
- 증빙 규칙은 파이썬과 같아야 함: 폴더 `증빙/{비목순번}_{safe_folder(비목)}/{세세목순번:02d}_{safe_folder(세세목)}/`, 파일 `{연번:04d}_{YYYYMMDD}_{slug(세세목)}_{slug(지급처)}_{금액}{ext}`, 같은 이름이면 `_2`, `_3`
- 집행액 = 전표제출 날짜가 있는 행(기존 규칙). 잔액 미리보기는 `예산(변경안 우선) − 입력된 모든 건 − 이번 건`
- 연번은 폼 저장 시 **값**(기존 최대 + 1)
- 작업 브랜치 `add-budget-google`(add-budget에서 분기), 워크트리 `D:/00. Dev_Folder/ptp_skill-google` — PR #44 Auto-fix가 원래 폴더를 계속 쓰므로 원래 폴더에서 브랜치를 바꾸지 않는다
- 커밋 메시지 끝: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
- 파이썬 테스트: `PYTHONUTF8=1 python -m unittest discover -s skills/ptp-budget/scripts -p "test_*.py"`, JS: `npm test`, 점검: `npm run check`, 플러그인 복사: `npm run build:data`

## Review Focus
1. 두 사람이 거의 동시에 저장 → 둘 다 다른 행·다른 연번에 남아야 함 (잠금 안에서 빈 행·연번을 다시 계산)
2. 사람이 직접 다음 행에 타이핑 중 폼 저장 → 저장 직전 그 행이 비었는지 다시 확인, 차 있으면 다음 빈 행
3. 세세목·지급처에 `/ : * ? " < > |`·괄호·㈜ → 파이썬과 같은 폴더·파일 이름
4. 남의 파일이라 이동 실패 → 정리 중단 없이 기록만
5. 50MB 넘는 파일·이미지(jpg/png)·확장자 대문자 → 폼에서 막기 / 소문자 확장자

---

### Task 1: 시험 파일과 확인표 (사용자 계정 시험)
**Files:** 저장소 변경 없음. 스크래치패드에 `google_spike/시험_사업비현황.xlsx`(test_init SETUP 가짜 값으로 `create`), `google_spike/확인표.md`
- [ ] 시험 xlsx 만들기(현재 `create`)
- [ ] 확인표: ① 구글 시트로 저장 후 집행현황 합계·집행률 값 ② 집행내역 표(필터·줄무늬)와 연번·비목·세목 수식(`[[#This Row],…]`, 이름 `비목구분`) ③ 지출분석 COUNTIFS(`집행내역[전표제출]`) 값 ④ 세세목 드롭다운 ⑤ 조건부 서식(데이터 막대·값 비교·수식) ⑥ 병합 ⑦ 행 하나 입력 후 집행액 반영 ⑧ `파일 > 다운로드 > xlsx` 후 받은 파일
- [ ] 사용자에게 파일·확인표 전달(SendUserFile). 받은 xlsx는 Claude가 `inspect`로 읽어 ⑧ 판정
- [ ] 결과를 spec 끝 `## 시험 결과`에 기록하고 Task 4의 분기(표 참조 유지 / 일반 범위로 바꿈) 결정 → ledger `Ruling:`

### Task 2: 순수 로직 `google/lib.js`
**Files:** Create `skills/ptp-budget/google/lib.js`, `tests/ptp-budget-gas.test.mjs`
**Interfaces (Produces, 전역 함수):**
- `slug(name, maxlen=20) -> string`, `payeeKey(name) -> string`, `safeFolder(name) -> string`
- `buildCategories(rows:[{비목,세목,세세목,예산,변경예산}]) -> [{비목,세목,세세목,비목순번,세세목순번,예산,변경예산}]` (파이썬 build_categories와 같은 번호)
- `evidenceFolder(cat) -> string[]` 예 `["증빙","2_간접비","01_회의비"]`
- `evidenceName(no, tradeDate, 세세목, 지급처, 금액, ext, seq=1) -> string`
- `nextSerial(rows) -> int`
- `findFreeRow(rows, autoCols, writeCols) -> int` (rows: `[{_row, values:{열:값}, formulas:Set, linked:bool}]`, 파이썬 append_table_rows 규칙: 마지막으로 찬 행 다음)
- `balance(cat, rows, amount) -> {budget, entered, after}`
- `runChecks(rows, cats, files) -> [{유형,연번,내용}]` (spec 점검 목록)
- `planTidy(rows, cats, files) -> {moves:[{fileId, folder:string[], name}], orphans:[fileId]}`
- [ ] 실패 테스트 작성 — 기대값은 파이썬에서 뽑은 값:
  - `slug('㈜가나식당')='가나식당'`, `slug('(주) 다라 / 상사')='다라상사'`, `slug('International Conference Services Ltd')='InternationalConfere'`, `payeeKey(같은 이름)='InternationalConferenceServicesLtd'`, `slug('한빛-123 (유)')='한빛123'`
  - `safeFolder('국내/여비')='국내·여비'`, `safeFolder('행사 : 대행*')='행사 대행'`, `safeFolder('  공백   많음 ')='공백 많음'`
  - `evidenceName(12,'2026-03-15','회의 식대 및 다과','㈜가나식당',84000,'.PDF')='0012_20260315_회의식대및다과_가나식당_84000.pdf'`, seq 2 → `…_84000_2.pdf`
  - 번호: 비목 A(세세목 a1,a2), B(b1) → b1 = 비목순번 2·세세목순번 1
  - findFreeRow: 연번만 수식인 빈 행들 사이 / 비고 링크만 있는 행 / linked 행 → 건너뜀
  - balance: 변경예산 있으면 변경예산 기준, 전표 미제출 행 포함
  - runChecks: 전표제출 없음·증빙 링크 없음·증빙 누락·링크 중복·미등록 증빙·중복 의심(payeeKey)·금액 오류(빈 칸·글자)·날짜 오류·세세목 미분류·예산 초과
  - planTidy: 이름 다른 파일 → move, 짝 없는 파일 → orphans, `_미등록` 안 파일은 그대로
- [ ] `npm test` 실패 확인 → 구현 → 통과 → 커밋 `feat(ptp-budget): 구글 시트판 순수 로직`

테스트 로드: `vm.runInNewContext(fs.readFileSync(lib), ctx)` 후 `ctx.slug` 등 사용(import/export 없음).

### Task 3: 구글 호출 `gas.js` + 화면 `sidebar.html` + 번들러
**Files:** Create `skills/ptp-budget/google/gas.js`, `skills/ptp-budget/google/sidebar.html`, `skills/ptp-budget/scripts/build_gas.py`; Modify `tests/ptp-budget-gas.test.mjs`; Create `skills/ptp-budget/scripts/test_build_gas.py`
**Interfaces:**
- Consumes: Task 2 함수
- Produces: `build_gas.bundle() -> str` (lib.js + gas.js + `const SIDEBAR_HTML = "…";`), `build_gas.write(path: Path) -> Path`
- 메뉴 함수(전역): `onOpen()`, `setup()`, `showEntryForm()`, `getFormData() -> {cats, payMethods, funds, user}`, `saveEntry(form) -> {row, 연번, links}`, `attachEvidence()`, `runChecksMenu()`, `tidyEvidenceMenu()`
- [ ] 실패 테스트(JS, 가짜 SpreadsheetApp·DriveApp·LockService·Utilities 객체):
  - `onOpen` → 메뉴 `사업비`에 항목 5개
  - `saveEntry` → 잠금 잡음·놓음, 빈 행에 값, 연번 = 최대+1, 입력자·입력시각, 비고 `=HYPERLINK("https://drive.google.com/file/d/ID/view","이름")`, 증빙 폴더 경로대로 생성
  - 저장 직전 행이 차 있으면 다음 행
  - 잠금 실패 → 오류 문구 `다른 분이 저장 중입니다. 잠시 후 다시 눌러 주세요`
  - 50MB 초과 → 저장 안 함
  - 이동 실패(권한) → `정리기록`에 `주인 실행 필요`
- [ ] 실패 테스트(파이썬): 번들 안에 `function onOpen`, `const SIDEBAR_HTML`, `import`/`export` 없음; node 로 번들 문법 검사(`node --check`)
- [ ] 구현 → 통과 → 커밋 `feat(ptp-budget): 시트 메뉴 스크립트`

### Task 4: `create --google`
**Files:** Modify `skills/ptp-budget/scripts/init_workbook.py`; Test `skills/ptp-budget/scripts/test_init_google.py`
**Interfaces:** `create(setup, out, …, google=False)`; google=True면 `out` 옆에 `사업비메뉴.gs`(build_gas.write), `구글_설치안내.md` 생성, 결과에 `gas`, `guide` 경로
- [ ] 실패 테스트: 집행내역 표에 `입력자`·`입력시각` 열 / 지출분석 D1(연도 사업연도±1)·D2(1~12) 드롭다운 / `요약` 시트가 첫 시트이고 총괄(예산·집행·집행률·잔액·기간 경과율) 수식 / gs·안내 파일 생성 / 안내 첫 줄에 개인정보·규정 경고 / `inspect(out)["formula_issues"] == []`
- [ ] Task 1 Ruling이 '일반 범위'면 구조적 참조를 A1 범위로 바꾸는 테스트 추가
- [ ] 구현 → 통과 → CLI `create … --google` → 커밋 `feat(ptp-budget): 구글 시트용 현황 파일 만들기`

### Task 5: 문서
**Files:** Modify `skills/ptp-budget/SKILL.md`(§1 표에 '구글 시트로 같이 쓰기' 줄, 새 절 `## 0-1. 구글 시트로 쓰기`), Create `skills/ptp-budget/references/google-sheets.md`(설치·공유·소유권 이전·메뉴 설명·한계)
- [ ] `npm run check` 통과, 가짜 값만(grep) → 커밋 `docs(ptp-budget): 구글 시트판 안내`

### Task 6: 실제 확인 (사용자 계정, 가짜 사업)
- [ ] `create --google`로 만든 묶음을 사용자에게 전달, 설치 → 메뉴 5개 실행 확인표
- [ ] 문제 → 재현 테스트 → 수정(RED→GREEN) → 커밋
- [ ] 끝나면 PR 여부를 사용자에게 묻는다
