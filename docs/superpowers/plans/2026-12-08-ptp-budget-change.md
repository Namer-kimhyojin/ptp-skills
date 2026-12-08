# ptp-budget 예산변경 — 이력 저장 · 승인 반영 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 수탁과제 예산변경을 차수별로 기록하고(요청·승인·반려), 승인되면 집행현황 예산액을 실제로 바꾼다. 당초 예산은 이력 0차로 남는다.

**Architecture:** 엑셀은 새 모듈 `scripts/budget_change.py`(request·approve·reject·history, CLI 같은 이름). 이력은 같은 통합문서의 값 시트 `예산변경이력`. 구글은 같은 모양의 시트와 메뉴 `예산변경 요청 기록`·`예산변경 승인 반영`·`예산변경 반려`(lib.js 순수 함수 + gas.js 호출).

**Spec:** 사용자 승인 설계(2026-12-08 대화): 요청 → 검토(기존 신구대조표) → 승인 반영(예산액 덮어쓰기, (안) 비움, 이력 승인) → 반려. 총액이 바뀌면 재원별 금액도 받아 고친다. 구글판도 같은 흐름.

## Global Constraints
- 공개 저장소: 테스트·문서는 가짜 값만
- 쓰기 전 잠김 확인 + 백업(`backup(xlsx, now)`), 실패하면 원본 그대로
- 이력 시트 열: `차수, 상태, 요청일, 승인일, 문서번호, 사유, 비목, 세세목, 변경 전, 변경 후, 증감` (상태 = 당초·요청·승인·반려)
- 0차(당초)는 처음 요청할 때 한 번만 모든 세세목 줄로 남긴다(변경 후 칸 = 당초 예산)
- 예산근거 시트(계획서 원본)는 바꾸지 않는다
- 커밋 끝줄 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`

## Review Focus
1. 요청 뒤 사용자가 (안) 칸을 손으로 고침 → 승인은 멈추고 "다시 요청 기록" 안내(무엇을 승인했는지 모호해지지 않게)
2. 요청만 하고 승인 전 다시 요청 → 같은 차수를 바꿔 쓴다(차수가 늘지 않음)
3. 총액이 바뀌는 변경 → 재원 2가지 이상이면 재원 금액 없이 승인 거부, 합이 새 총액과 다르면 거부. 재원 1가지·없음이면 자동
4. 승인 후 다음 요청의 변경 전 = 승인된 금액, 차수 = 2
5. 승인 반영 뒤 집행내역 값·수식은 그대로, 소계·합계·잔액·집행률·대시보드는 수식이라 따라 바뀐다

### Task 1: 엑셀 `budget_change.py`
- 테스트 `test_budget_change.py`: request(값·이력·0차), request 다시(같은 차수), 열에서 기록(changes 없이), approve(예산액·(안)·이력·집행내역 그대로), 다음 차수, (안) 다르면 거부, 총액 변경 재원 필요·합 불일치·재원 표·사업비 문구, 재원 1가지 자동, reject, 대기 없음 approve 거부, 잠김
- [ ] 실패 → 구현 → 통과 → 커밋

### Task 2: 구글
- lib.js `nextChange(history, lines)`·`changeRows(...)`·`planApprove(...)` 순수 함수, gas.js 메뉴 3개, sheets.js `예산변경이력` 시트 계획
- 테스트 `tests/ptp-budget-gas*.test.mjs` 에 같은 경우
- [ ] 실패 → 구현 → 통과 → 커밋

### Task 3: 문서·플러그인 사본·검증
- SKILL.md 8단계 다시 쓰기(예시 중심), references(workbook-format·google-sheets), `npm run build:data`, `npm run check`, 전체 테스트, 실제 엑셀로 열어 확인
- [ ] 커밋·푸시·PR
