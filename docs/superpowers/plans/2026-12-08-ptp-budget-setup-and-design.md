# ptp-budget 처음 설정 · 원장 하나로 · 시트 디자인 · 재단계정 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 처음 설정에서 사업정보·원장(구글|엑셀)을 정하고, 엑셀·구글 시트를 한 팔레트와 그래프 2개로 다시 꾸미며, 재단 자체 예산계정을 확인표·대시보드·증빙 점검에 반영한다.

**Architecture:** 엑셀 모양은 새 모듈 `scripts/design.py` 하나가 맡는다(팔레트 바꾸기 `restyle`, 대시보드+차트 `add_dashboard`). `init_workbook.create` 가 만들 때 부르고, 이미 쓰는 파일은 `init_workbook.py restyle` 로 백업 후 같은 함수를 부른다. 재단계정 기준은 사용자 PC 의 JSON(공개 저장소에 넣지 않음)을 `setup.json` `계정기준` 으로 가리킨다. 구글은 `sheets.js` 계획에 차트 항목을 더하고 `gas.js` 가 그린다.

**Tech Stack:** Python 3 표준 라이브러리(xlsx XML 직접 편집), Google Apps Script(ES5), node:test, unittest.

**Spec:** `docs/superpowers/specs/2026-12-08-ptp-budget-setup-and-design.md` + 사용자 추가 요청(재단 예산계정 기준 반영, 2026-12-08)

## Global Constraints
- 공개 저장소: 실제 사업명·금액·업체·사람 이름·재단 내부 기준 문서 내용을 넣지 않는다. 테스트·문서는 가짜 값
- 팔레트(엑셀·구글 같음): 남색 머리글 `1F3A5F`(글자 흰색) · 보조 머리글 연남색 `DCE6F1` · 소계 연회색 `F2F2F2` · 합계 `D9D9D9` + 굵은 글자 + 굵은 위선 · 입력 칸 연노랑 `FFFFCC` · 경고만 빨강. 노랑 `FFFF00` 없음
- 그래프 2개: 비목별 예산 대비 집행(예산·집행 막대), 재원별 예산 대비 집행(재원 2가지 이상일 때만)
- 원장: `setup.json` `"원장": "google" | "excel"`(없으면 묻기, 권장 google). 다른 쪽 만들기 명령은 거부하고 `--also` 일 때만 만든다
- 기존 사업비현황.xlsx 는 사용자 승인 + 백업 후에만 restyle
- 커밋 끝줄 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`

## Review Focus
1. 엑셀이 다시 저장한 파일(스타일 순서가 바뀐 파일)에 restyle → 채움 번호가 아니라 색 값으로 찾아 바꿔야 한다
2. 재원 1가지 사업 → 재원 그래프·표를 만들지 않는다(빈 차트 금지)
3. 이미 대시보드가 있는 파일에 restyle 을 두 번 → 시트·차트가 두 벌이 되지 않는다
4. 대시보드를 맨 앞에 넣은 뒤 인쇄 범위(localSheetId)가 집행현황을 계속 가리킨다
5. 계정기준 파일이 없거나 JSON 이 깨짐 → 확인표에 문제로 알리고 만들지 않는다(조용히 무시 금지)

---

### Task 1: setup.json 사업정보·원장·계정기준 검사

**Files:**
- Modify: `skills/ptp-budget/scripts/init_workbook.py` (check_setup, report, create, create_google, main)
- Create: `skills/ptp-budget/scripts/accounts.py` (재단계정 기준 읽기·추천)
- Test: `skills/ptp-budget/scripts/test_setup_info.py`

**Interfaces:**
- Produces: `accounts.load(path) -> list[dict]` (`[{"이름": str, "설명": str}]`, 깨지면 ValueError), `accounts.suggest(세세목: str, std: list[dict], n=2) -> list[str]` (이름·설명과 겹치는 낱말 수 순, 0점 제외)
- Produces: `check_setup` 반환에 `info: dict`(사업정보), `ledger: str|None`(원장), `account_notes: list[str]`
- `create(..., also=False)`, `create_google(..., also=False)`: 원장이 다른 쪽이면 ValueError `"이 사업은 구글 원장입니다(setup.json 원장) → create-google 을 쓰거나 --also"`

- [ ] 테스트: `test_ledger_choice_must_be_google_or_excel`(원장 "drive" → problem `원장은 google 또는 excel`), `test_create_refuses_other_ledger`, `test_create_also_allows`, `test_account_not_in_standard_is_problem`(`재단계정 '회의비' 가 재단 기준에 없음`), `test_missing_standard_file_is_problem`, `test_empty_account_gets_suggestion`(세세목 '평가위원 수당', 기준에 전문가 활용비 설명 '자문, 평가수당 등' → note 에 `추천: 전문가 활용비`), `test_info_shown_in_report`
- [ ] 실패 확인 → 구현 → 통과 → 커밋

### Task 2: 증빙 예산과목 ≠ 재단계정 점검

**Files:** Modify `scripts/append_rows.py` (check), Test `scripts/test_split.py` 옆 `test_append.py`

**Interfaces:** items.json 항목의 선택 키 `"예산과목"`(지출결의서에 찍힌 재단 계정). 집행현황 계정 열(`layout.lines[].계정`)과 다르면 이유 `증빙 예산과목 '사업추진비' ≠ 재단계정 '회의행사비'` (HARD 아님: 확인 필요로 보이고 사용자 확인 후 쓸 수 있음)

- [ ] 테스트 `test_budget_account_mismatch_flagged`, `test_budget_account_match_ok` → 실패 → 구현 → 통과 → 커밋

### Task 3: 엑셀 팔레트 restyle

**Files:** Create `scripts/design.py`, Modify `scripts/xlsx_io.py` (`Editor.add_sheet(name, xml, first=False) -> str` 로 put_value_sheet 의 시트 추가부 분리), Test `scripts/test_design.py`

**Interfaces:** `design.restyle(ed: Editor) -> None`
- styles.xml 채움을 색 값으로 바꿈: `rgb FFFFFF00`→`FFD9D9D9`, `theme 8`(비목 열)·`theme 4 tint -0.25`(머리글)·`theme 5 tint -0.25`(예상집행 머리글)→`FF1F3A5F`, `theme 6 tint 0.8`·`theme 5 tint 0.8`·`theme 4 tint 0.8`→`FFDCE6F1`, `theme 3`(제목 띠)→`FF1F3A5F`
- 합계 채움을 쓰는 xf: 굵은 글꼴 + 위 테두리 medium
- 모든 시트 dataBar 색 → `FFB4C7E7`(집행률) / `FFD9D9D9`(비율), x14 dataBar 에 같은 fillColor
- 집행내역: pageSetup `orientation="landscape" fitToWidth="1" fitToHeight="0"` + sheetPr fitToPage + `_xlnm.Print_Titles` 머리글 행
- 두 번 불러도 결과가 같다
- [ ] 테스트 `test_restyle_removes_yellow`, `test_restyle_by_color_not_index`(채움 순서를 바꾼 styles.xml), `test_total_row_bold_top_border`, `test_databar_light`, `test_ledger_prints_one_page_wide`, `test_restyle_idempotent` → 실패 → 구현 → 통과 → 커밋

### Task 4: 엑셀 대시보드 + 차트 2개

**Files:** Modify `scripts/design.py`, `scripts/init_workbook.py` (_build 끝에서 restyle·add_dashboard, `restyle` CLI), Test `scripts/test_design.py`

**Interfaces:** `design.add_dashboard(ed: Editor, info: dict | None = None) -> None` — 집행현황을 `inspect` 로 읽어
- 맨 앞 시트 `대시보드`(있으면 바꿔 씀, 차트도 한 벌): 제목·사업기간·사업정보 한 줄, 카드 5개(예산·집행·잔액·집행률·기간 경과율, 수식은 집행현황 합계 줄), `▣ 비목별` 표(소계 줄 참조), 재원 2가지 이상이면 `▣ 재원별` 표(SUMIFS 집행내역 재원구분·전표제출), 집행현황에 재단계정이 있으면 `▣ 재단계정별` 표(SUMIFS 집행현황 계정 열), `▣ 경고` 표(예산 초과 세세목·전표 미제출 건)
- 차트: `xl/charts/chartN.xml` 묶은 가로 막대(예산 연남색·집행 남색), drawing 새 번호, content types, 시트 rels
- workbook.xml: 대시보드 sheet 를 맨 앞, definedName localSheetId +1, activeTab 0, 다른 시트 tabSelected 지움
- `python init_workbook.py restyle 사업비.xlsx` : 잠김 확인 → 백업 → restyle + add_dashboard → 같은 파일에 저장, 집행내역 값은 그대로
- [ ] 테스트 `test_dashboard_first_sheet_and_print_area_still_status`, `test_dashboard_two_charts_with_funds`, `test_dashboard_one_chart_single_fund`, `test_dashboard_twice_one_copy`, `test_account_table_when_accounts`, `test_restyle_cli_backs_up_and_keeps_rows` → 실패 → 구현 → 통과 → 엑셀 COM 으로 PDF 렌더해 눈으로 확인 → 커밋

### Task 5: 구글 — 저장 중복 확인 · 요약 차트 · 사업정보

**Files:** Modify `google/lib.js` (`findDuplicate(rows, form) -> row|null`, 지급처 payeeKey+금액+거래일), `google/gas.js` (saveEntry: `forceDup` 없으면 `{needConfirm:true, dup:{row,연번}}`; build_ 에서 `s.charts` 그리기), `google/sheets.js` (summaryPlan_: 사업정보 줄, `s.charts`, 재단계정별 표), `google/sidebar.html` (dup 확인창), `scripts/init_workbook.py` google_project 에 `사업정보`
- Test: `tests/ptp-budget-gas.test.mjs`, `tests/ptp-budget-gas-menu.test.mjs`, `tests/ptp-budget-gas-build.test.mjs`, `tests/ptp-budget-gas-sidebar.test.mjs`
- [ ] 테스트 `findDuplicate same payee amount date`, `saveEntry asks before duplicate`, `saveEntry forceDup saves`, `sidebar confirms duplicate`, `summary has two charts with funds / one without`, `summary shows 사업정보` → 실패 → 구현 → 통과 → 커밋

### Task 6: 문서 · 플러그인 사본 · 검증
- SKILL.md 0단계: 사업정보 질문(보기+예시) → 원장 고르기 → 재단계정 기준(JSON 만들기: 기준 문서를 kordoc 으로 읽어 `{"계정": [{"이름","설명"}]}`) → 확인표 추천 확인. 3단계: 예산과목 키. 디자인/restyle 명령
- references: workbook-format.md(대시보드), google-sheets.md(차트·중복)
- `npm run build:data`, `npm run check`, Python·Node 전체 테스트
- [ ] 커밋·푸시
