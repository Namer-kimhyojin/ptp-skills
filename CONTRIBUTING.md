# 참여 안내

스킬을 새로 올리거나 고치고 싶을 때 읽는 글입니다. 개발 지식은 필요 없습니다. 스킬을 쓰기만 한다면 GitHub 계정이 필요 없고, 이 글도 읽지 않아도 됩니다.

## 스킬 폴더 구조

스킬 하나는 폴더 하나입니다. 폴더는 `skills/` 아래에 둡니다.

```
skills/
  내-스킬-이름/
    SKILL.md        AI가 읽는 작업 지침
    catalog.yaml    사이트에 보여 줄 소개 정보
```

폴더 이름은 `ptp-` 뒤에 업무를 나타내는 짧은 영어 단어 하나를 붙입니다. 영문 소문자와 하이픈(-)만 쓰고, 되도록 `ptp-` 포함 12자 이내로 합니다. 이 이름이 AI에서 스킬을 부를 때 쓰는 호출명(예: Codex의 `$ptp-press`)이 됩니다.

| 스킬 | 폴더 이름 |
|---|---|
| 보도자료 작성 | `ptp-press` |
| SNS 홍보물 제작·게시 | `ptp-sns` |
| 회의 결과문서 작성 | `ptp-meeting` |
| 발표자료 제작 | `ptp-deck` |
| 공고레이더 | `ptp-radar` |
| 평가위원회 안내자료 | `ptp-eval-brief` |
| 계약 업무 안내 | `ptp-contract-guide` |
| 사업비 관리·정산 | `ptp-budget` |
| 보고서 자동 작성 | `ptp-report` |
| RCMS 집행 등록 | `ptp-rcms` |
| 시내출장비 정산 | `ptp-local` |
| 업추비 대장 설치 | `ptp-receipt` |

## 방법 1. 웹에서 폴더 올리기

GitHub 계정이 있고 저장소에 로그인한 상태에서 합니다.

1. 저장소 첫 화면에서 `skills` 폴더를 엽니다.
2. 오른쪽 위 "Add file → Upload files"를 누릅니다.
3. 스킬 폴더를 통째로 끌어다 놓습니다.
4. 아래쪽에서 변경 내용을 한 줄로 적습니다. 예: 회의록 스킬 추가
5. "Create a new branch for this commit and start a pull request"를 고릅니다. 내 이름으로 된 새 브랜치가 만들어집니다.
6. "Commit changes"를 누릅니다.
7. 이어지는 화면에서 "Create pull request"를 누릅니다.

파일 하나만 새로 만들 때는 "Add file → Create new file"을 씁니다. 이미 있는 파일을 고칠 때는 파일을 열어 연필 모양 편집 버튼을 누르고, 고친 뒤 "Commit changes", "Propose changes" 순서로 진행합니다. 이 경우에도 새 브랜치로 올라가고 PR을 만들 수 있습니다.

PR은 "고친 내용을 확인해 달라"는 요청입니다. 관리자가 확인한 뒤 합칩니다. 합쳐지면 사이트가 자동으로 새로 만들어집니다.

## catalog.yaml 쓰는 법

사이트의 스킬 카드와 상세 화면에 쓰이는 정보입니다. 아래는 실제 예시입니다.

```yaml
title: 보도자료 작성
summary: 계획안·행사자료를 주면 포항TP 양식 보도자료(HWPX)로 작성·검수
category: 보도·홍보
version: 1.0.0
owner: 포항테크노파크
outputs: [hwpx]
tags: [보도, 언론, 홍보, 한글 양식]
examples:
  - "첨부한 행사 계획안으로 보도자료 써줘"
  - "이번 달 기업 모집 공고를 보도자료로 만들어줘"
process:
  - { title: 자료 받기, desc: "계획안·행사자료와 담당자 정보, 원장명 확인" }
  - { title: 제목 고르기, desc: "제목·부제목 3~5안 중 선택" }
  - { title: 검수·HWPX, desc: "원자료 대조 후 배포 양식 HWPX로 작성" }
compat:
  claude:  { level: full,    note: 초안·검수·HWPX 파일 생성까지 (Python 설치 필요) }
  chatgpt: { level: full,    note: "Codex 화면에서 초안·검수·HWPX 파일까지 (Python 필요). 대화·프로젝트에서는 초안까지" }
  gemini:  { level: partial, note: 초안 작성까지. HWPX는 양식에 직접 붙여넣기 }
```

각 칸의 뜻입니다.

| 칸 | 설명 |
|---|---|
| `title` | 스킬 이름. 짧게 씁니다. |
| `summary` | 한 줄 설명. 무엇을 주면 무엇이 나오는지 적습니다. |
| `category` | 분류. `categories.yaml`에 있는 이름만 쓸 수 있습니다. |
| `version` | 버전. 처음에는 `1.0.0`. 고칠 때마다 올립니다. |
| `owner` | 담당 기관 또는 부서. |
| `outputs` | 결과물 형식. 1개 이상 필수입니다. 아래 목록에서 고릅니다. |
| `tags` | 검색에 걸릴 키워드. 선택입니다. 업무 이름, 문서 이름처럼 직원이 검색할 만한 말을 적습니다. |
| `updated` | 마지막으로 고친 날짜(연-월-일). 선택입니다. 없으면 GitHub 수정 기록의 날짜를 씁니다. |
| `examples` | AI에게 실제로 하는 말 예시. 1개 이상 필수입니다. |
| `process` | 작업 흐름 도식. 선택입니다. 3~6단계를 `{ title: 짧은 이름, desc: "한 줄 설명" }`으로 적으면 스킬 상세 화면에 순서도로 나옵니다. title은 12자, desc는 40자 이내입니다. |
| `former_names` | 예전 폴더 이름 목록. 선택입니다. 스킬 이름을 바꿨을 때 적으면 예전 이름의 변경 이력도 상세 화면에 함께 나옵니다. 예: `[write-pohang-tp-press-release]` |
| `gemini_exclude` | Gemini용 zip에서 뺄 경로 목록. 선택입니다. Gemini는 한 스킬에 파일 100개까지라, 넘으면 여기에 Gemini에서 쓰지 않는 폴더(예: `scripts/`)를 적습니다. 적지 않으면 지침 → 참고 문서 → 자산 → 설정 → 스크립트 순으로 100개까지 담습니다. |
| `compat` | AI 앱별 지원 정도. 세 곳(claude, chatgpt, gemini)을 모두 적습니다. Codex는 ChatGPT 앱 안에 있으므로 `chatgpt`에 함께 적고, 앱 안에서 가장 잘 되는 방법을 기준으로 level을 정합니다. 쉼표가 들어간 note는 따옴표로 감쌉니다. |

`outputs`에 쓸 수 있는 값입니다. 여러 개면 `[hwpx, xlsx]`처럼 적습니다.

- `hwpx`: 한글 파일
- `docx`: 워드 파일
- `xlsx`: 엑셀 파일
- `pptx`: PPT 파일
- `pdf`: PDF 파일
- `html`: HTML 파일
- `png`: 이미지 파일(PNG)
- `mp4`: 영상 파일(MP4)
- `text`: 파일 없이 채팅 답변으로 받는 글

`compat`의 `level`은 세 가지 중 하나입니다.

- `full`: 끝까지 됩니다.
- `partial`: 일부만 됩니다. `note`에 어디까지 되는지 적습니다.
- `none`: 쓸 수 없습니다.

## 개인정보 금지

저장소는 공개입니다. 누구나 볼 수 있습니다. 아래는 절대 올리지 마세요.

- 이름, 전화번호, 이메일, 주민등록번호, 계좌번호
- 비공개 내부 문서, 심사 자료, 기업 내부 정보
- 비밀번호, 인증키, 토큰

예시 문서는 가짜 이름과 번호로 바꿔서 올립니다. 자동 점검이 개인정보처럼 보이는 글자를 찾으면 실패로 표시됩니다.

## 자동 점검 결과 읽기

PR을 만들면 `check`라는 점검이 자동으로 돕니다. PR 화면 아래쪽 "Checks"에 결과가 나옵니다.

1. 초록색 표시: 통과입니다. 관리자 확인을 기다리면 됩니다.
2. 빨간색 표시: 실패입니다. "Details"를 누릅니다.
3. 열린 화면에서 빨간 X가 붙은 단계를 펼칩니다.
4. `점검 실패: 오류 N건`이라는 줄을 찾습니다. 그 아래 ` - `로 시작하는 줄들이 문제 목록입니다. 어느 파일의 어느 칸이 문제인지 적혀 있습니다. (맨 아래의 "Process completed with exit code 1"은 GitHub가 붙이는 일반 문구라 읽을 필요 없습니다.)
5. 해당 파일을 고쳐서 같은 PR에 다시 올립니다. 점검이 자동으로 다시 돕니다.

자주 나오는 실패는 이렇습니다.

- 필수 칸이 빠졌습니다: `catalog.yaml`에 위 표의 칸을 모두 적었는지 봅니다.
- 분류가 없습니다: `category`가 `categories.yaml`에 있는 이름인지 봅니다.
- outputs 값을 쓸 수 없습니다: `outputs`에 위 목록의 값(hwpx, docx, xlsx, pptx, pdf, html, png, mp4, text)만 적었는지 봅니다.
- 개인정보가 의심됩니다: 알려 준 파일에서 해당 글자를 지웁니다.
- 넣을 수 없는 파일이 있습니다: 아래 "SKILL.md와 파일 규칙"을 봅니다.

노란색 경고는 실패가 아닙니다.

- "실행 코드 검토 필요": 스킬의 `scripts/` 폴더가 바뀌었다는 알림입니다. 관리자가 코드를 더 꼼꼼히 봅니다.
- "플러그인 정보(marketplace.json·plugins 폴더)가 최신이 아닙니다": 스킬을 추가하거나 고치면 PR에서는 늘 나오는 정상 경고입니다. 관리자가 병합 후 처리하니 신경 쓰지 않아도 됩니다. `plugins/` 폴더는 직접 고치지 마세요.

## SKILL.md와 파일 규칙

- `SKILL.md` 맨 위에 프런트매터가 필요합니다. `name`(폴더 이름과 같게, 영문 소문자·숫자·하이픈)과 `description`(언제 쓰는 스킬인지 설명)을 적습니다.
- `description`은 200자 이내로, `<` `>` 기호 없이 씁니다. 폴더 이름에는 `claude`, `anthropic`을 넣을 수 없습니다. claude.ai에 스킬을 올릴 때의 규칙입니다.
- 스킬 폴더 전체 크기는 50MB를 넘을 수 없습니다.
- 아래 파일·폴더는 넣을 수 없습니다: `__pycache__/`, `*.pyc`, `.env`, 이름에 `.backup-`이 들어간 폴더, `runtime-python.txt`, `.venv/`, `venv/`

## 관리자용

스킬을 추가하거나 고친 PR을 병합한 뒤에는 플러그인 정보를 새로 만들어야 합니다. 플러그인 정보는 `.claude-plugin/marketplace.json`과, 플러그인마다 스킬을 복사해 둔 `plugins/<플러그인 이름>/` 폴더입니다. 스킬마다 `plugins/<스킬 이름>/`이 생기고, 전체 묶음은 `plugins/ptp-all/`입니다.

1. 최신 main을 받습니다.
2. `npm run build`를 실행합니다.
3. 바뀐 `.claude-plugin/marketplace.json`과 `plugins/` 폴더를 PR로 올려 병합합니다.

이 작업 전까지는 main의 `check`가 빨갛게 나오고, 플러그인으로 설치한 사용자(데스크톱 앱·Claude Code)는 바뀐 스킬을 받지 못합니다.

## 막힐 때

이슈 탭에서 "스킬 요청" 또는 "오류 신고"를 작성해 주세요.
