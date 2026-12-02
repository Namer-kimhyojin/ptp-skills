---
name: "ptp-deck"
description: "자료(문서·수치·메모)로 포항테크노파크 발표자료를 단일 HTML로 만든다(인쇄·PDF). 비율·색·타이포그래피·밀도를 보기로 묻고 HTML 디자인 시안을 고르게 한 뒤 발표 유형별 흐름으로 완성한다. getdesign.md 스타일 86종과 카메라 모션을 입힌다. '발표자료 만들어줘', '현장방문·성과보고 자료', '노션 스타일 발표자료' 요청에 사용."
---

# 포항테크노파크 발표자료 제작

사용자가 준 자료(보고서, 공문, 엑셀, 메모, 수치)를 읽고 **기획안 단계 없이, 디자인 시안 확인 한 번을 거쳐 완성된 발표자료**를 만든다. 결과물은 쪽(기본 A4 가로) 여러 장으로 이루어진 **단일 HTML 파일 한 개**이고, 브라우저에서 넘겨 보며 발표하고, 브라우저 인쇄(Ctrl+P)로 PDF가 된다. 사업·부서·행사 종류와 무관하게 재단 안에서 범용으로 쓴다.

이 문서만으로 동작한다. CSS·JS·마크업이 모두 여기 들어 있어 별도 아티팩트, 디자인 시스템, 글꼴 파일, 네트워크 접속에 의존하지 않는다(글꼴은 있으면 쓰고 없으면 시스템 글꼴로 대체한다). 예외는 선택 기능인 "차트(Chart.js)"·"차트(ECharts)"다. 쓰면 인터넷에서 차트 도구를 불러오고, 연결이 없으면 같은 데이터를 표로 보여 준다. "QR 코드"는 도구를 파일 안에 넣으므로 인터넷 없이도 그려진다.

- 쪽 틀은 같고 내용만 바뀐다. 이 문서의 CSS·JS·마크업 조각을 그대로 쓰고, 새 스타일을 임의로 만들지 않는다.
- 슬라이드 기획 문서(MD)만 필요하면 이 스킬이 아니라 슬라이드 기획 스킬을 쓴다. PowerPoint(.pptx)를 명시적으로 요청받으면 pptx 스킬을 쓴다.

## 시작 전 확인 질문 (먼저 묻는다)

사용자에게 묻는 것은 **두 번까지**다. ① 디자인 보기 질문(자료를 읽기 전), ② 시안 선택(시안을 보여 준 뒤). 그 밖에는 되묻지 않는다. 질문 도구(AskUserQuestion 등)가 있으면 그것으로, 없으면 번호 목록과 보기로 쓴다. 최신 요청과 공식 제출 양식의 조건이 있으면 그것을 먼저 따른다.

**① 디자인 보기 질문.** 비율·색·타이포그래피·밀도 네 가지 중 **사용자가 지정하지 않은 것만** 한 번에 묻는다. 각 질문의 첫 보기는 "시안으로 비교해서 고를게요 (추천)"이고, 나머지는 아래 "디자인 보기"의 값이다.

| 질문 | 보기(첫 보기는 모두 "시안으로 비교") |
|---|---|
| 비율 | A4 가로(인쇄·배포 겸용) / 16:9(화면 발표) / 4:3 |
| 색·스타일 | 포항TP 파랑 / getdesign 스타일(86종) / 청록·차콜 등 다른 색 — 스타일 이름("노션 스타일")은 직접 입력 |
| 타이포그래피 | 절제(서체 하나·작은 제목) / 표준 / 적극(굵은 제목 서체·큰 제목과 숫자) — 원하는 서체 이름은 직접 입력 |
| 밀도 | 발표형(글 적게·크게) / 표준 / 상세(표·근거 많이) / 배포·보고서형(작게·촘촘하게) — "글씨 더 크게", "한 쪽에 더 많이"처럼 직접 입력 가능 |

- 서체를 이름으로 말하면("프리텐다드로", "G마켓 산스") 타이포그래피 질문 대신 그 서체로 정하고, 강도는 표준으로 둔다.
- 네 가지를 모두 이미 지정했거나, "바로 만들어", "알아서", "시안 없이"라고 하면 질문과 시안을 건너뛰고 바로 만든다(지정하지 않은 값은 A안 값). 무인 실행이면 묻지 않고 A안 값으로 만든다.
- **스타일 이름을 말하면**("노션 스타일로", "IBM처럼") 색·타이포그래피 질문은 하지 않고 "스타일 모음"대로 그 스타일을 쓴다. "getdesign 스타일"만 고르면 주제에 맞는 셋을 골라 시안으로 비교하게 하고 갤러리(`examples/style-gallery.html`)를 함께 보여 준다.
- 기관 서식·PPT·참조 이미지·로고 색을 주면 색 질문은 하지 않고 그 색을 쓴다("서식·참조" 적용 방법).
- 발표 목적·청중, 쪽수·발표 시간, 발표자·일자, 공개 범위는 이 질문에 넣지 않는다. 자료와 요청에서 추정하고, 추정값을 시안 안내에 적어 시안을 고를 때 함께 고치게 한다. 추정할 수 없는 항목은 쓰지 않는다(공개 범위는 내부용).

**② 시안 선택.** 아래 "디자인 시안"대로 시안 파일을 만들어 보여 주고 고르게 한다. 고른 안으로 전체 자료를 만든다.

답을 받은 뒤 적용 방법:

- **크기:** `:root`의 `--sw`·`--sh`와 `@page size`를 바꾼다. A4 가로 `297mm × 210mm`(`@page{size:A4 landscape}`), 16:9 `338mm × 190mm`(`@page{size:338mm 190mm}`), 4:3 `280mm × 210mm`(`@page{size:280mm 210mm}`). 검수 스크립트의 PDF 크기도 같은 값으로 맞춘다. 16:9는 세로가 10% 짧으므로 넘침 검사에서 걸리기 쉽다. 쪽당 내용을 줄인다. 행사장·대형 스크린에서 띄우는 자료면 현장 화면 비율을 먼저 확인하라고 한 줄 알린다(대부분 16:9, A4 가로를 16:9 화면에 띄우면 좌우가 빈다). 세 가지에 없는 비율(21:9 등)은 16:9로 만들고 그렇게 했다고 알린다.
- **서식·참조:** 색 참조가 있으면 `:root`의 `--blue`(주색)·`--red`(강조색)와 파생색(`--pale`, `--sky`, `--sky-soft`, `--line-card`)만 바꾼다(다른 새 색은 추가하지 않는다). 레이아웃 참조(PPT·이미지)는 쪽 유형 카탈로그에서 가장 가까운 유형을 고르는 근거로 쓰고, 참조 문서의 로고·그림은 사용자가 사용을 허락한 경우만 넣는다. 기관 서식이 PPT로만 제공되고 그대로 써야 하면 이 스킬 대신 pptx 스킬을 쓴다고 알린다.
- **공개 범위:** 외부 공유본에는 목적에 필요한 정보만 담는다(내부 검토 수치, 개인정보, 협의 중 내용은 뺀다). 공개가 필요한 출처는 해당 쪽 `note` 또는 부록에 표시한다.
- **분량·시간:** 쪽당 발표 1.5~2분으로 잡는다(표지·목차·간지·감사 제외). 시간이 주어지면 `시간 ÷ 2`쪽 안팎(예: 10분 → 5~6쪽 내용 + 표지·감사), 쪽수가 주어지면 `쪽수 × 2분`을 발표 시간으로 알린다. 둘 다 없으면 자료의 분량·주제 수로 8~14쪽을 추정하고 예상 발표 시간을 답변에 적는다. 세부 근거가 많으면 본문을 줄이고 부록으로 보낸다.
- **색·글꼴·타이포그래피:** "디자인 보기"의 색·글꼴 조합 값을 `:root`에 넣고, 강도가 절제·적극이면 `<body data-type="calm">`·`<body data-type="bold">`를 준다.
- **밀도:** 고른 밀도를 덱 기본값(`<div id="deck" data-density="…">`)으로 넣고, 쪽마다 다르게 할 곳만 `data-density`를 적는다. 단계마다 글자 크기가 함께 바뀐다("콘텐츠 밀도"). 사용자가 말한 양·크기를 따르고, 스킬이 임의로 양을 줄이지 않는다.
- **목적·기본 정보:** 발표 유형으로 흐름을 고른다(아래). 발표자·소속은 표지 하단(`cover-bottom`)과 감사 쪽에, 발표일자는 표지 `cover-top`과 감사 쪽에 넣는다. 실적 기준일은 수치가 있는 쪽에 쓴다. 입력하지 않은 항목은 쓰지 않는다(날짜를 임의로 만들지 않는다).

## 입력과 기본값

| 항목 | 기본값 | 사용자가 주면 |
|---|---|---|
| 크기 | A4 가로 | 디자인 보기 질문·시안 선택 |
| 색·글꼴·스타일 | 포항TP 파랑 · 프리텐다드 | 디자인 보기 질문·시안 선택, 스타일 모음(86종), 기관 서식이 있으면 그 색 |
| 공개 범위 | 내부용 | 외부 공유본이면 정보 범위와 출처 표시 조정 |
| 발표 유형·목적 | 자료에서 판단(현장방문 자료면 현장방문형, 실적표 중심이면 성과보고형) | 시안 선택 때 고친 값 |
| 기관명 | 포항테크노파크 | 그대로 교체 |
| 자료 제목·사업명 | 자료에서 뽑는다 | 우선 적용 |
| 일자·장소·청중·기준일 | 자료에서 뽑고 없으면 쓰지 않는다 | 표지·감사 쪽·수치 쪽에 넣는다 |
| 쪽수·발표시간 | 내용에 따라 8~14쪽(표지·감사 포함), 쪽당 1.5~2분 | 지정 쪽수·시간 우선 |
| 밀도 | 표준(2단계, 글자 100%) | 디자인 보기 질문·시안 선택. 4단계(밀집)까지, 글자 배율 직접 지정 가능 |
| 표지·목차 | 내용 5쪽 이하: 간결형 표지(A2), 목차 없음 / 6쪽 이상: 기본형 표지(A1, 섹션 안내 없이) + 목차(Y) | 표지 형태 지정 가능 |
| 마무리 | 목적에 맞는 마무리 쪽 + 감사 쪽 | 감사 쪽 생략 가능 |
| 로고 | 재단 CI(`assets/`) — 표지·감사 쪽 | 다른 기관 자료면 쓰지 않음 |
| 사진·그림 | 쓰지 않는다 | 제공된 파일만, 한 장씩 도판으로 |
| 배경 그림 | 쓰지 않는다 | 제공·캔바·생성 이미지를 `has-art`로("배경 그림 가져오기·만들기") |

자료가 부족해도 물어보기 전에 가능한 데까지 만든다. 자료에 없는 수치·날짜·기관명·인용은 만들어 넣지 않는다. 판단에 꼭 필요한 정보가 빠졌으면 확인된 내용으로 먼저 구성하고, 빠진 항목은 쪽에 자리표시를 넣지 말고 마지막 답변의 "확인이 필요한 항목"으로 알린다. 내용이 비면 그 쪽을 줄이거나 뺀다.

## 작업 순서

0. **디자인 보기 질문.** 위 "시작 전 확인 질문" ①을 한 번에 묻고 답을 받는다.
1. **발표 설계.** 발표 목적을 한 문장으로, 청중(역할·사전 지식·궁금해할 것·결정 권한)과 핵심 메시지(청중이 기억할 것과 발표 후 판단·행동), 범위(대상 사업·지역·기관, 집계 기간·기준일, 비교 대상)를 정한다. 여러 목적이 섞이면 발표 직후 청중이 해야 할 판단·행동을 기준으로 하나를 고른다. 보여 주고 싶은 것을 나열하지 말고 청중이 얻고 싶은 결과에서 출발한다. 설득이 필요한 발표(기획·제안·협력·모집)는 아래 "설득형 발표의 여섯 요소"를 쪽 구성표에 대응시킨다.
2. **자료 읽기와 사실 정리.** 첨부 파일을 형식에 맞는 방법으로 끝까지 읽고 "자료 정리와 수치 기준"에 따라 핵심 사실과 지표를 뽑는다. 숫자는 원문에서 다시 확인한다.
3. **흐름과 쪽 구성표.** (모션·대본을 쓰면 "대본과 연출"대로 할 말부터 쓴다.) "발표 유형별 흐름"에서 흐름을 고르고, 섹션 3~4개(01~04)로 묶는다. 표지 형태·목차 여부를 정하고, 쪽마다 "결론 문장(h2) + 쪽 유형 + 밀도 단계"를 먼저 쓴 뒤, 제목만 이어 읽어도 발표가 되는지 확인한다. 쪽당 주장은 하나.
4. **디자인 시안.** 지정하지 않은 항목이 있으면 "디자인 시안"대로 대표 쪽 3장씩 담은 시안 파일을 만들어 보여 주고, 사용자가 고르면 그 값으로 확정한다. 시안을 건너뛰는 경우는 "시작 전 확인 질문"을 본다.
5. **HTML 작성.** 아래 "파일 구성"의 틀에 쪽을 채운다. 파일은 작업 폴더에 내용을 나타내는 영문 파일명(예 `site-visit-2026.html`)으로 저장한다. 긴 파일이므로 틀(head, 툴바, CSS, JS)을 먼저 쓰고 쪽을 나눠 추가해도 된다.
6. **넘침 검사.** "검수"의 스크립트를 실행해 넘친 쪽을 고친다. 넘침이 없을 때까지 반복한다.
7. **눈으로 확인과 원자료 대조.** 쪽별 화면 이미지를 실제 발표 순서로 보며 정렬·겹침·빈 쪽을 확인하고, 표시한 수치·날짜·명칭을 원자료와 다시 대조한다(검수 체크리스트).
8. **전달.** 완성한 `.html` 파일을 사용자에게 전달한다. 파일 전달 도구가 있으면 그것으로 보내고, 없으면 저장 경로를 알려 준다. 사용자가 PDF를 요청하거나 실행 환경에서 만들 수 있으면 PDF도 같이 만들고, 여러 형식이면 서로 같은 최종 내용인지 대조한다. 답변은 다음 순서로 짧게 쓴다.
   - 무엇을 어떤 유형·흐름으로 몇 쪽(예상 발표 시간)으로 만들었는지 한두 문장
   - 기본값으로 정한 항목
   - 확인이 필요한 항목(자료에 없어 뺀 것, 자료 간 차이가 있는 수치와 택한 기준)
   - 주요 수치의 출처 메모(수치 → 자료명·쪽/시트·기준일). 파일로 만들지 않고 답변에만 쓴다.
   - 여는 곳 한 줄: Claude 앱의 미리보기 창·메일 미리보기에서는 그림만 보이고 버튼이 동작하지 않는다. 파일을 Chrome·Edge로 연다(더블클릭 또는 브라우저 창에 끌어다 놓기).
   - 사용법 한 줄(브라우저로 열고 ‘편집’으로 글 수정·이동·크기 조절 후 ‘저장’, ‘발표 시작’, 인쇄는 Ctrl+P → 선택한 크기·여백 없음·배경 그래픽 켜기)

## 디자인 보기

색과 글꼴은 아래 표의 값이나 "스타일 모음"의 값만 쓴다. 새 색·새 글꼴을 임의로 만들지 않는다. 빨강(`--red`, `--red-ink`)은 상태 표시용이라 어느 안에서도 바꾸지 않는다. 모든 주색은 흰 바탕 글자 대비 4.5:1 이상이다. 색은 **계열**(파랑·초록·보라·무채)로 묶어 고른다. 같은 계열끼리는 나란히 놓으면 거의 같아 보인다.

**포인트 색** — 주색 한 가지로만 칠하면 밋밋하다. 테마마다 표의 포인트 색 하나를 `--accent`(장식용)·`--accent-ink`(글자용, 흰 바탕 대비 4.5:1 이상)로 함께 넣는다. CSS가 정해진 자리에만 쓴다: 쪽 머리글 섹션 번호 밑줄, 표 머리행 밑줄, 지표·사실 카드의 작은 라벨, 표지 제목 위 짧은 띠, 감사 쪽 띠 끝, 표지 섹션 안내 번호, 작은 분류 라벨(`eyebrow`), 적극 타이포의 본문 핵심어(`kw`), 표지 장면의 해·중심점. 덱을 넘겨 볼 때 쪽마다 포인트 색이 한두 군데 보이는 정도가 알맞다. 포인트 색은 상태 표시(빨강), 차트, 긴 글, 큰 면적에는 쓰지 않는다. 사용자가 포인트 색을 지정하면 그 색을 쓰고 글자용은 대비 4.5:1이 되게 어둡게 만든다.

**색** — `:root`(시안에서는 각 안의 `style`)에 주색 다섯 값과 포인트 색 두 값을 함께 넣는다.

| 이름 | 계열 | 쓰기 좋은 경우 | `--blue` | `--pale` | `--sky` | `--sky-soft` | `--line-card` | 포인트 `--accent` / `--accent-ink` |
|---|---|---|---|---|---|---|---|---|
| 포항TP 파랑 (기본) | 파랑 | 대부분의 보고·설명 | `#005BAC` | `#edf4fb` | `#eaf2fa` | `#edf5fe` | `#c9d9e9` | 주황 `#F5821E` / `#B85A06` |
| CI 짙은 파랑 | 파랑 | 재단 공식 행사·대외 발표 | `#0D4D96` | `#ecf2f9` | `#e7eef7` | `#eef3fa` | `#c5d3e6` | 주황 `#F5821E` / `#B85A06` |
| 청록 | 초록 | 산업·에너지·해양 주제 | `#00737A` | `#e8f4f4` | `#e3f1f1` | `#ebf6f6` | `#bfdcdc` | 주황 `#F5821E` / `#B85A06` |
| 남색 | 파랑 | 정책·예산·심사처럼 차분해야 할 때 | `#243B6B` | `#eceff6` | `#e8ebf3` | `#eef0f7` | `#c7cee0` | 골드 `#D4A017` / `#8A6A00` |
| 숲 초록 | 초록 | 환경·농업·바이오·탄소중립 | `#2E7D4F` | `#f0f6f3` | `#edf4f0` | `#f2f7f4` | `#d5e5dc` | 앰버 `#E8A33D` / `#94600A` |
| 보라 | 보라 | 교육·문화·행사·창업 | `#5B3FA0` | `#f4f2f8` | `#f1eff7` | `#f5f3f9` | `#ded9ec` | 민트 `#1FB5A2` / `#0B7A6C` |
| 차콜 | 무채 | 격식 있는 보고·심사, 사진이 많은 자료 | `#3B4452` | `#f1f2f3` | `#eeeff0` | `#f3f4f5` | `#d8dadc` | 하늘 `#3FA9F5` / `#0B6FB8` |

**글꼴 조합** — 모두 무료 웹폰트(상업적 이용 가능, 대부분 SIL OFL)다. `--font`(본문)와 `--font-head`(제목 h1·h2)를 **둘 다** 넣는다. 끝에는 항상 `"Malgun Gothic","맑은 고딕","Apple SD Gothic Neo",sans-serif`를 붙여 인터넷이 없을 때 맑은 고딕으로 보이게 한다(아래 표는 앞부분만 적음).

| 조합 | 느낌·쓰는 곳 | `--font-head` | `--font` | 불러오기 |
|---|---|---|---|---|
| 프리텐다드 (기본) | 현대적·가독성, 대부분의 자료 | `"Pretendard Variable",Pretendard` | 같음 | 프리텐다드 링크 |
| SUIT | 단정·기하, 도표 많은 자료 | `"SUIT Variable"` | 같음 | CSS에 들어 있음 |
| 본고딕 | 무난함 | `"Noto Sans KR"` | 같음 | Google `Noto+Sans+KR:wght@400;700;800` |
| 페이퍼로지 제목 | 친근하고 힘 있음, 보고·설명 | `Paperlogy` | 프리텐다드 | CSS에 들어 있음 + 프리텐다드 링크 |
| G마켓 산스 제목 | 굵고 시원함, 행사·홍보·모집 | `GmarketSans` | 프리텐다드 | CSS에 들어 있음 + 프리텐다드 링크 |
| 명조 제목 | 격식, 정책·심사·공식 보고 | `"Noto Serif KR","Batang","바탕",serif` | 프리텐다드 | Google `Noto+Serif+KR:wght@700;900` + 프리텐다드 링크 |
| IBM Plex | 기술·데이터 | `"IBM Plex Sans KR"` | 같음 | Google `IBM+Plex+Sans+KR:wght@400;600;700` |

- SUIT·G마켓 산스·페이퍼로지는 CSS의 `@font-face`에 이미 있어 쓸 때만 내려받는다. 프리텐다드는 "글꼴"의 링크, Google 글꼴은 `<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=…&display=swap">`(preconnect 두 줄 포함)로 넣는다. 고른 조합에 필요한 링크만 넣는다.
- 한 덱에 서체는 조합 하나(제목 서체 + 본문 서체)까지. 쪽마다 바꾸지 않는다.

**타이포그래피 강도** — `<body data-type="…">`(시안은 `section.variant`의 속성)로 정한다. 강도마다 기본 조합이 있고, 사용자가 서체를 말하면 그 서체를 쓴다.

| 강도 | `data-type` | 하는 일 | 기본 조합 | 어울리는 자료 |
|---|---|---|---|---|
| 절제 | `calm` | 제목·표지·핵심 문장을 기본보다 작게, 제목 속 강조색 없음, 서체 하나 | 프리텐다드 | 내부 보고·배포·읽는 자료 |
| 표준 | 없음(기본) | 기본 크기. 제목(h2)에서 핵심어 하나만 `<em>`으로 주색 강조 가능 | 프리텐다드 또는 페이퍼로지 제목 | 대부분 |
| 적극 | `bold` | 제목·표지·숫자·핵심 문장을 크게, 자간을 좁혀 굵게. 제목 핵심어 `<em>`, 본문 핵심어 `<span class="kw">`(쪽당 하나) | G마켓 산스 제목 또는 페이퍼로지 제목 | 행사·홍보·제안 발표·모집 |

- 적극은 제목이 커지므로 제목을 한 줄(약 24자) 안으로 쓴다. 넘침 검사에서 걸리면 문장을 줄이고, 글자 크기는 줄이지 않는다.
- 명조 제목은 절제·표준과 함께 쓴다(적극의 큰 명조는 무거워 보인다).

## 스타일 모음 (getdesign.md 86종)

포항TP 기본 디자인 대신 고를 수 있는 스타일이다. 공개 DESIGN.md 모음(getdesign.md, 공식 패키지 `getdesign` 0.6.26, MIT)의 무료 템플릿 **86종 전부**를 발표자료용으로 바꿔 `assets/styles/`에 담았다. 쪽 유형·발표·편집·인쇄 기능은 그대로이고 색·글꼴·모서리·카드·표·표지 모양만 바뀐다.

| 성격 | 어울리는 자료 | 스타일 이름 |
|---|---|---|
| 격식 | 공식 보고·정책·심사 | bmw · coinbase · hp · ibm · kraken · mastercard · mercury · oracle · sap · stripe · superhuman |
| 미니멀 | 임원 보고·짧은 발표 | apple · bugatti · cal · linear.app · mobbin · ollama · spacex · tesla · vercel · x.ai |
| 기술 | 기술·데이터·AI 과제 | clickhouse · composio · cursor · dji · expo · hashicorp · mintlify · mongodb · nvidia · opencode.ai · raycast · sentry · supabase · together.ai · voltagent · warp |
| 편집 | 배포·읽는 보고서 | airtable · aljazeera · claude · cohere · elevenlabs · lovable · nerdwallet · oura · resend · runwayml · sanity · wired |
| 친근 | 교육·행사·사업 소개 | airbnb · clay · discord · figma · intercom · jobright · meta · minimax · miro · mydealz · notion · pinterest · posthog · slack · starbucks · webflow · wise · zapier |
| 강렬 | 홍보·모집·대형 화면 | 1win · binance · bmw-m · ferrari · framer · lamborghini · mistral.ai · nike · playstation · renault · replicate · revolut · shopify · spotify · theverge · uber · vodafone |
| 복고 | 가벼운 행사 | dell-1996 · nintendo-2001 |

**고르기**
- 이름(영문·한글 발음 모두)이나 느낌("따뜻한 종이 느낌")을 말하면 `python scripts/deck_style.py list <검색어>`로 찾는다. 검색어 없이 쓰면 전체 목록과 한 줄 설명이 나온다. 눈으로 고르려면 `examples/style-gallery.html`(검색·성격별 보기)을 전달한다.
- 사용자가 고르지 않았으면 주제에 맞는 **표지 모양과 성격이 서로 다른 셋**을 시안으로 낸다. 추천이 없을 때는 격식 있는 보고 `ibm`, 읽는 보고서 `nerdwallet`, 교육·행사 `notion`.
- 공공기관 자료에 맞지 않는 업종의 이름(`1win` 같은 도박 서비스)은 사용자가 이름을 말할 때만 쓰고 추천하지 않는다.

**입히기** — 쪽 HTML에 CSS·JS를 넣은 다음(파일 구성의 넣기 코드 실행 뒤) 실행한다. 완성된 덱도 같은 명령으로 스타일을 바꾸거나 걷어낸다.

```
python scripts/deck_style.py apply deck.html notion   # 입히기·바꾸기
python scripts/deck_style.py apply deck.html none     # 포항TP 기본으로
```

- 글꼴 링크, `:root` 값, 스타일 층 CSS, `<body>`의 `data-gd`·`data-cover`·`data-card`·`data-table`을 넣고, 표지 바탕이 진하면 재단 로고를 흰색판으로 바꾼다. `:root`의 색·글꼴을 손으로 고치지 않는다(크기 `--sw`·`--sh`와 `@page`, `data-density`, `data-type`은 그대로 쓴다).
- **시안:** `<style>`에 `/*DECK_CSS*/`·시안 CSS 뒤로 `deck_style.py css`의 출력을 붙이고, 안마다 `section.variant`에 `deck_style.py variant <이름>`이 내는 속성을 쓴다. 함께 나온 글꼴 링크를 `<head>`에 넣고, "표지 로고"가 white면 로고를 `-white` 파일로 쓴다.
- 입힌 뒤 "검수"를 다시 한다. 글꼴 폭이 달라 넘칠 수 있다.
- 코드 실행이 안 되는 환경이면 `assets/styles/themes.json`에서 그 스타일의 `vars`를 `:root`에, `attrs`를 `<body>`에 옮기고 `assets/styles/style-layer.css`를 `<style>` 끝에 붙인다.

**지킬 것**
- 발표자료 안에는 그 기업의 **이름·로고·그림·광고 문구를 넣지 않는다.** 시안 설명·답변에만 "notion 스타일 참고"로 적는다. 그 기업이 만들었거나 제휴한 것처럼 보이게 하지 않는다.
- 진행·예상을 나타내는 빨강과 선 모양은 어떤 스타일에서도 그대로다. 그래서 주색이 빨강·노랑인 스타일은 본문의 데이터 색을 먹색으로 바꾸고 원래 색은 표지와 포인트에만 쓴다.
- 브랜드 전용 글꼴은 무료 한글 글꼴로 대신한다. 원래 어두운 화면인 스타일은 표지·간지만 어둡게 하고 본문은 흰 바탕으로 둔다(인쇄·가독성).
- 재단 공식 서식·CI를 지켜야 하는 자료는 스타일을 쓰지 않고 포항TP 기본으로 만든다.

**늘리기** — 사용자가 다른 DESIGN.md 파일을 주면(사이트에서 새로 나온 것, 직접 만든 것) `python scripts/deck_style.py convert <파일> <이름>`으로 변환해 바로 쓴다. 사이트 약관상 자동 수집은 하지 않고, 유료로 산 파일의 변환본은 공개 저장소에 올리지 않는다. 사이트 목록의 나머지(500종 이상으로 안내)는 요청·구매해야 받는 것이라 들어 있지 않다.

## 디자인 시안

지정하지 않은 항목이 하나라도 있으면, 전체 자료를 만들기 전에 **시안 파일 하나**(`<영문이름>-시안.html`)를 만들어 보여 주고 고르게 한다.

**만드는 것**
- 시안은 **3개(A·B·C)**. 안마다 **대표 쪽 3장**: 표지 + 첫 핵심 쪽(R·F·B 중 실제 첫 내용 쪽) + 수치 쪽(표·그래프가 있는 쪽, 없으면 둘째 내용 쪽).
- 실제 자료로 만든다. 세 안의 제목·수치·문장은 같고 디자인만 다르다. 밀도가 열린 항목이면 안마다 `#deck`(시안은 `section.variant`)에 `data-density`를 주고 핵심 쪽의 글 양을 그 단계에 맞춘다(글자 크기는 단계에 따라 자동으로 바뀐다).
- 사용자가 정한 항목은 세 안이 같고, 열린 항목만 아래처럼 바꾼다. 네 가지를 모두 정했으면 표지 형태만 다른 2안(A·B)으로 만든다.

| 열린 항목 | A안 | B안 | C안 |
|---|---|---|---|
| 비율 | A4 가로 | 16:9 | A4 가로 |
| 색(계열·포인트가 모두 다르게) | 포항TP 파랑 + 주황 | 숲 초록 + 앰버 (주제가 산업·해양이면 청록 + 주황, 이때 A안 포인트와 겹치지 않게 조정) | 차콜 + 하늘 또는 보라 + 민트 |
| 타이포그래피 | 표준 · 프리텐다드 | 적극 · G마켓 산스 제목 + 프리텐다드 | 절제 · 명조 제목 + 프리텐다드 |
| 밀도 | 표준(2) | 발표형(1) | 배포·보고서형(4) |
| 표지(항상) | A1 기본형 | A3 띠형 | A2 간결형 |

**세 안은 서로 다르게 느껴져야 한다.** 사용자가 참조 자료(서식·이미지·로고 색)나 구체적인 색 요청을 주지 않았으면, 세 안의 색은 반드시 **서로 다른 계열**에서 하나씩 고른다(파랑 계열인 포항TP 파랑·CI 짙은 파랑·남색 가운데 둘을 함께 쓰지 않는다). 표지 형태·타이포그래피도 표대로 안마다 다르게 해서, 축소 화면으로 나란히 봐도 한눈에 구별되게 한다.

- 주제에 맞는 색을 A안에 둔다(환경·바이오 → 숲 초록, 교육·문화·행사 → 보라, 격식 있는 심사 → 차콜, 그 밖 → 포항TP 파랑). 나머지 두 안은 남은 계열에서 하나씩.
- 재단 공식 행사면 파랑 계열 자리에 포항TP 파랑 대신 CI 짙은 파랑을 쓴다.
- 세 안의 포인트 색도 겹치지 않게 한다(예: 포항TP 파랑+주황 · 숲 초록+앰버 · 차콜+하늘). 청록을 쓰면 포인트가 주황이라 A안(주황)과 겹치므로 A안이 포항TP 파랑일 때는 초록 계열 자리에 숲 초록을 쓴다.
- 사용자가 getdesign 스타일을 원했으면 A·B·C안의 색·타이포그래피·표지 대신 서로 다른 스타일 셋을 쓴다(비율·밀도는 표대로). 스타일 하나를 이름으로 정했으면 그 스타일로 두고 밀도·표지 형태만 다르게 한다.
- 사용자가 참조 자료나 색을 주었으면 세 안 모두 그 색으로 두고, 틀·서체·밀도만 다르게 한다(포인트 색은 참조에 있으면 그 색, 없으면 표에서 어울리는 것).
- 시안을 다 만든 뒤 세 안을 나란히 찍은 화면에서 색이 비슷해 보이면 계열을 바꿔 다시 만든다.

**파일 틀** — 툴바·편집·발표 기능은 넣지 않는다. 쪽은 본 자료와 같은 마크업·CSS로 만든다. 안마다 `section.variant`의 `style`에 그 안의 크기·색·글꼴 값을 넣는다. **`style` 속성 안에서는 글꼴 이름을 작은따옴표로** 쓴다(`--font:'Noto Sans KR','Malgun Gothic',sans-serif`). 큰따옴표를 쓰면 속성이 끊겨 그 안의 값이 모두 무시된다.

```html
<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>자료 제목 — 디자인 시안</title>
…프리텐다드 링크 + 세 안에 쓴 Google 글꼴 링크(명조 등)…
<style>/*DECK_CSS*/
…아래 "시안 CSS"…</style></head>
<body class="compare">
<header class="cmp-top"><h1>자료 제목 — 디자인 시안</h1><p>같은 내용을 세 가지 디자인으로 만들었습니다. 쪽을 누르면 크게 보입니다(Esc로 닫기).</p></header>
<section class="variant" data-type="…" style="--sw:297mm;--sh:210mm;--blue:#005BAC;--pale:#edf4fb;--sky:#eaf2fa;--sky-soft:#edf5fe;--line-card:#c9d9e9;--font:…;--font-head:…">
<div class="variant-head"><b>A안</b><span>A4 가로 · 포항TP 파랑 · 타이포 표준(프리텐다드) · 밀도 표준 · 표지 기본형</span></div>
<div class="variant-sheets">…sheet-wrap 3개(표지·핵심 쪽·수치 쪽)…</div></section>
…B안·C안 section…
<script>…아래 "시안 JS"…</script></body></html>
```

시안 CSS:

```css
html:has(body.compare){scroll-snap-type:none}body.compare{padding:20px 24px 40px;background:#eef2f6}
.cmp-top{max-width:1500px;margin:0 auto 18px}.cmp-top h1{margin:0 0 6px;font-size:20pt;font-family:inherit}.cmp-top p{margin:0;font-size:12.5pt;color:var(--muted)}
.variant{max-width:1500px;margin:0 auto 24px;padding:16px 18px 18px;background:#fff;border:1px solid var(--line);border-radius:12px;font-family:var(--font)}
.variant-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:14px;margin-bottom:12px}.variant-head b{font-size:17pt;color:var(--blue)}.variant-head span{font-size:12pt;color:var(--muted)}
.variant-sheets{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;align-items:start}
.variant .sheet-wrap{width:100%;height:auto;margin:0;cursor:zoom-in;scroll-snap-align:none}.variant .sheet{box-shadow:0 2px 10px #15233522}
.variant .sheet-wrap.big{position:fixed;inset:0;z-index:50;width:auto;height:auto!important;background:rgba(15,23,42,.84);cursor:zoom-out}
@media(max-width:900px){.variant-sheets{grid-template-columns:1fr}}
```

시안 JS:

```js
function fitAll(){document.querySelectorAll('.variant .sheet-wrap').forEach(w=>{const s=w.firstElementChild,W=s.offsetWidth,H=s.offsetHeight;if(w.classList.contains('big')){const k=Math.min((innerWidth-60)/W,(innerHeight-60)/H);s.style.transform='translate('+(innerWidth-W*k)/2+'px,'+(innerHeight-H*k)/2+'px) scale('+k+')'}else{const k=w.clientWidth/W;s.style.transform='scale('+k+')';w.style.height=H*k+'px'}})}
function closeBig(){const o=document.querySelector('.sheet-wrap.big');if(o){o.classList.remove('big');fitAll();return true}return false}
document.addEventListener('click',e=>{if(closeBig())return;const w=e.target.closest('.variant .sheet-wrap');if(w){w.classList.add('big');fitAll()}});
addEventListener('keydown',e=>{if(e.key==='Escape')closeBig()});addEventListener('resize',fitAll);document.fonts&&document.fonts.ready.then(fitAll);fitAll();
```

수치 쪽에 Chart.js 차트를 쓰면 시안 파일에도 "차트"의 불러오기 태그와, JS 중 `/* ===== 차트(Chart.js, 선택)` 주석부터 `cjsInit` 실행 줄까지를 함께 넣는다.

**검사와 보여 주기**
- "검수"의 넘침 검사를 시안 파일에도 돌린다(`overflow`가 `[]`). 브라우저 자동화가 되면 시안 파일 전체를 한 장 화면 이미지로 찍어 직접 확인한다.
- 시안 파일을 전달한다(파일 전달 도구가 있으면 HTML과 화면 이미지를 함께 보내고, 없으면 경로). 안내는 짧게: 세 안의 차이 한 줄씩, 추정한 기본 정보(발표 유형·청중, 예상 쪽수와 발표 시간, 발표자·일자, 공개 범위).
- 질문 도구로 고르게 한다. 질문 1 "어느 시안으로 만들까요?" — 보기 `A안 …`·`B안 …`·`C안 …`(설명에 비율·색·타이포그래피·밀도), 직접 입력으로 "A안에 B안 색"처럼 섞기. 질문 2 "추정한 구성이 맞나요?" — 보기 "맞아요"·"고칠게요"(직접 입력). 질문 3 "발표 효과를 넣을까요?"(여러 개 선택) — 보기 "넣지 않음"·"자동 연출(차례로 등장·막대 차오르기·사진 선명해짐)"·"클릭마다 순차 등장"·"모션(카메라 전환·줌·이어지는 개체)". 숫자 올라가기·호버 강조는 직접 입력으로 받는다. 배경 영상은 사용자가 영상 파일을 줄 때만 묻는다. 타이머 쪽·참여형 계산기·Chart.js·ECharts 차트·QR 코드는 사용자가 요청하거나 자료에 맞을 때만 쓴다("발표 효과", "차트", "QR 코드" 참고).
- 섞은 조합은 항목별로 해당 안의 값을 가져온다. 시안에 없던 값(예: 4:3)을 말하면 그 값으로 만든다.
- 고른 뒤에는 다시 묻지 않고 전체 자료를 만든다. 최종 답변의 "기본값으로 정한 항목"에 고른 안과 값(비율·색·타이포그래피 강도와 서체·밀도·표지·효과)을 적는다.

## 자료 정리와 수치 기준

1. **출처와 범위를 기록한다.** 주요 주장마다 자료명, 버전 또는 확인일, 해당 쪽·시트·셀, 적용 범위를 작업 메모로 남긴다(답변의 출처 메모로 쓴다).
2. **자료마다 확인할 것을 정한다.** 승인된 계획에서는 목표와 범위, 실적표에서는 현재 결과, 회의록에서는 합의와 검토 사항, 담당자 설명에서는 최신 변경 상태를 본다. 자료 간 우선순위를 사용자가 정하면 따른다.
3. **자료 간 차이를 확인한다.** 총괄표와 세부 내역이 다르면 대상, 기간, 중복, 집계 정의, 갱신일을 대조한다. 결론을 바꾸는 차이는 기준을 하나 정해 쓰고 수치 옆이나 `note`에 집계 범위를 밝히며, 답변의 "확인이 필요한 항목"에 적는다.
4. **날짜를 구분한다.** 발표일, 사업 운영 기간, 실적 기준일, 조사일이 다르면 그 쪽을 읽는 데 필요한 날짜를 해당 쪽에 넣는다(`year-caption`, `note`, `page-context`).

자료의 성격에 따라 쪽 위의 표기와 모양을 정한다.

| 자료의 성격 | 표기 예시 | 표현(클래스) |
|---|---|---|
| 확인된 사실·완료 실적 | 완료, 확정 실적, 승인 완료 | 파랑 실선: `status done`, `state complete`, `metric primary`, `outcome` |
| 특정 시점 집계 | 기준일 현재 집계, 중간 집계, 잠정치 | 파랑 실선 + 기준일 표기(`note` 또는 `year-caption`) |
| 진행 중인 조치 | 시행 중, 협의 중, 검증 중 | 빨강 점선: `state live`, 표의 `tr.tint` |
| 가정에 따른 추정 | 예상, 전망 + 기준·조건 짧게 | `metric forecast`, `outcome projected`, `status pending`, 막대 빗금 `<i>` |
| 앞으로 할 일 | 계획, 추진 예정 + 담당·시점 | 점점선: `status planned`, `improve future` |
| 제안·관계자 의견 | 제안, 검토안, 면담 의견 + 발언 주체·시점 | `status pending` 또는 `board dashed` |
| 확인되지 않은 항목 | 확인 중, 미집계, 해당 없음 | 글자로만 표기(빈칸·0과 구분) |

상태는 글자와 선 모양(실선·점선·점점선·빗금)으로 먼저 구분되게 하고 색은 보조로 쓴다. 빨강은 글자로는 `red-ink`(#b32a23)만 쓴다. 추정치가 들어간 쪽에는 반드시 `note`로 추정 기준과 "최종 수치는 종료 후 확정"을 쓴다.

### 지표를 비교할 때

- 지표명에 측정 대상을 드러낸다(신청자·참여자·수료자·취업자는 단계마다 다른 수치). 사람과 건수, 신규와 누계, 월간과 연간, 중복 제거 전과 후를 구분한다.
- 비율 옆에 분자·분모 또는 집계 기준을 쓴다. **달성률 = 실적 ÷ 목표 × 100**, **전환율 = 다음 단계 도달 대상 ÷ 이전 단계 대상 × 100**. 분모가 0이거나 확인되지 않으면 계산하지 않고 사유를 쓴다.
- 증감은 같은 범위·기간·단위·집계 방식끼리 비교한다. 조건이 다르면 병기하고, 비율의 차이는 %p로 쓴다.
- 전망은 현재 집계, 앞으로 반영될 값, 전망 합계와 성립 조건을 함께 보여 준다(유형 G·H). 이미 달성한 목표와 조건 충족 시 달성 가능한 목표를 문구와 배치로 구분한다.
- 사업 전체 예산·목표와 당해연도 배정·집행·실적을 따로 쓴다. 합계는 집계 범위가 맞고 중복을 처리할 수 있을 때만 쓴다. 공란·미집계·0을 구분한다.
- 목표보다 낮은 값이나 주요 한계가 판단에 영향을 주면 원인, 대응, 확인 시점을 같은 쪽에 쓴다. 활동량(교육 횟수)과 실제 변화(수료·취업)를 구분한다.

## 발표 유형별 흐름

자료와 요청(시안 선택 때 고친 값 포함)으로 유형을 고른다. 모든 유형의 틀은 `표지 → (목차) → 본문 흐름 → 마무리 → 감사 → (부록)`이다. 아래는 예시 흐름이며, 청중이 먼저 답을 듣고 싶어 하는 질문을 기준으로 순서를 바꾸고 필요한 단계만 쓴다. 괄호는 주로 쓰는 쪽 유형(아래 카탈로그)이다.

| 유형 | 권장 흐름 |
|---|---|
| 사업 소개·대외 설명 | 추진 배경 → 사업 개요·대상(B) → 주요 서비스·활동(C·D) → 제공 가치 → 참여·문의 방법 |
| 기획·제안·공모 | 해결할 문제와 수요 → 목표 → 사업 내용·차별점(C·K·V) → 추진체계(T) → 일정·예산(N·I) → 성과 측정·요청 사항 |
| 착수·중간보고·정례회의 | 핵심 현황(F·R) → 주요 진척(C·Q) → 일정·실적 차이(I·N) → 현안·대응(C) → 담당·다음 일정(M) |
| 성과·최종·평가보고 | 핵심 성과(F·R) → 목표 대비 실적(G·H) → 정량·정성 근거(P·Q·U·E) → 한계와 학습 → 후속 활용(M) |
| 정책·의사결정·예산 보고 | 결정 요청(R) → 배경·제약 → 대안 비교(S) → 권고안과 판단 근거(X) → 비용·일정·후속 조치(M) |
| 현장방문·점검·이슈 대응 | 방문 목적·핵심 쟁점(B) → 운영 현황(D·E) → 확인 사항과 개선 조치(C·V) → 현장 확인·논의 → 후속 계획(M) |
| 협력 제안·투자 유치 | 협력 기회 → 각 주체의 필요(K) → 공동 실행안 → 역할·자원·일정(T·N) → 합의·요청 사항 |
| 교육·워크숍 | 학습 목표 → 핵심 개념 → 사례·시연(E) → 활동·이해 확인 → 적용 방법 |
| 행사 안내·홍보·모집 | 대상이 얻는 가치 → 대상·일시·장소(B) → 프로그램(D) → 신청·참여 방법 |

**설득형 발표의 여섯 요소** (기획·제안·공모, 협력 제안·투자 유치, 행사 안내·모집에 적용. 보고형에는 쓰지 않는다)

| 요소 | 쪽에서 보여 줄 것 | 주로 쓰는 유형 |
|---|---|---|
| 청중이 얻고 싶은 결과 | 상대(심사위원·기업·참여자)가 이 발표에서 얻으려는 것 한 문장 | X, R |
| 문제 | 드러난 문제(수치·현황)와 청중이 실제로 걱정하는 점(부담·위험·불확실성) | F, Q, P |
| 신뢰 근거 | 공감 한 줄 + 근거(수행 실적·협력 이력·수치·참여자 평가) | F, L, Z |
| 계획 | 따라갈 수 있는 단계(과정)와 걱정을 줄이는 약속(지원 범위·일정·책임 주체) | I, N, T |
| 요청 행동 | 바로 할 일 하나(승인·신청·협약). 부담이 크면 작은 첫 행동(상담·자료 요청) | M, `ask` |
| 결과의 차이 | 선택했을 때 달라지는 모습과 선택하지 않았을 때의 손실. 자료에 근거한 것만 | V, G |

자료에 없는 걱정·손실·후기를 지어내지 않는다. 근거가 없는 요소는 빼고 나머지로 구성한다.

내용별로 담을 것:

- **사업 개요**: 목적, 수혜·참여 대상, 사업 기간, 수행 주체와 역할, 주요 활동. 예산과 범위는 판단·이해에 필요한 만큼.
- **운영 현황**: 실제 업무 흐름, 담당 주체, 이용·참여 방식, 확인할 지점.
- **성과**: 목표와 실적, 그 성과가 의미하는 변화, 대표 사례(사례가 적용되는 범위 포함).
- **현안과 개선**: 확인된 상황 → 현재 조치 → 후속 계획. 조치 적용 시점과 향후 시행 조건을 밝힌다.
- **수요 맞춤 추진안**(J·K): 대상별 요구 → 확인한 수요 → 바꿀 내용 → 다음 일정. 면담·협의·합의·체결·실행 상태를 구분한다.
- **실험·시범사업**(J): 가설, 바꿀 내용, 판단 기준을 한곳에 두고 대상·기간·표본·상태를 함께 쓴다. 결과·학습·다음 실행과 비교 조건·판단 한계를 같이 제시한다.
- **마무리**: 발표 목적에 맞춘다. 회의·보고는 결정·요청·담당·일정(M), 홍보·모집은 참여 방법, 교육은 적용 과제나 질의응답으로 끝낸다. 그 뒤에 감사 쪽(O)을 둔다(사용자가 원하지 않거나 정례회의처럼 형식이 맞지 않으면 생략).
- **부록**: 본문 판단에 필요하지 않은 세부 근거(상세 표, 산식, 출처 목록)는 감사 쪽 뒤에 섹션 이름 "부록"으로 둔다. 머리글 섹션 번호는 `부록`으로 쓴다.

## 쪽 구성 원칙

- **h2는 주제어가 아니라 결론 한 문장**이다: "교육 공간과 안내의 실제 작동 여부 점검", "완료 수료 집계 261명 · 진행중 예상 수료 60명". 교육·질의응답 자료는 핵심 질문을 제목으로 써도 된다("수료 후 취업까지 무엇이 달라졌나"). 두 줄을 넘기지 않는다(27pt, 약 28자 안팎 한 줄).
- h2 길이는 쪽끼리 비슷하게 맞춘다(한 줄 권장). 어떤 쪽은 한 줄, 어떤 쪽은 두 줄로 들쭉날쭉하면 산만해 보인다.
- 한 쪽에 핵심 주장 하나와 그것을 받치는 카드·표 하나. 열은 2~3개. 한 줄 밴드(`band`)는 쪽당 한 개.
- 읽는 순서: 제목 → 핵심 시각 요소 → 짧은 설명 → 기준일·단위. 내용이 많으면 우선순위를 정해 문장을 압축하고, 세부 근거는 부록으로 보낸다.
- 보여 주는 방식은 "레이아웃 설계 6"의 표를 따른다. 두 집단을 비교할 때는 크기·눈금·단위·정렬을 맞춘다.
- 나란한 카드(2단·3단·2×2) 안의 글 분량을 비슷하게 맞춘다. 한 카드만 길면 짧은 쪽을 보강하지 말고 긴 쪽을 줄이거나 `note`로 뺀다.
- 문장 속에 숫자가 셋 이상 이어지면 글로 두지 말고 지표 카드(F)·막대(Q)·표로 바꾼다.
- 사진은 현장·제품·사례를 보여 줄 때만(E), 배경 그림은 분위기 보완용으로만(`has-art`) 쓰고 둘을 섞지 않는다. 글자와 대비가 충분한지 본다.
- 섹션 번호(01~04)는 표지 하단 `cover-route`의 순서와 같게 하고, 머리글 왼쪽에 쪽마다 반복한다.
- 문장은 개조식 명사형으로 끝낸다("~ 강화", "~ 적용 중", "~ 계획"). 마침표를 찍지 않는다. 이모지·감탄 표현을 쓰지 않는다.
- 숫자는 단위를 붙여 구체적으로 쓴다(261명, 66시간, 10.21.–11.4.). 날짜는 `2026. 11. 04.`, 기간은 `2024–2028년`.
- 바닥글: `{기관명} · {자료 제목}` 과 `02 / 12`. 쪽 번호는 마지막에 총 쪽수로 다시 맞춘다(툴바의 `1 / N`도).

## 레이아웃 설계

쪽 틀(머리글 · h2 · 본문 · 바닥글)은 고정이고, 본문(`main`) 안에서 아래 원칙으로 배치를 고른다.

**1. 항목 수로 배치를 정한다**

| 같은 무게의 항목 수 | 배치 | 유형 |
|---|---|---|
| 1개(핵심 문장·결론) | 한 덩어리 크게 | X, R |
| 2개 | 2단 비교 | G, H, V, `two-cols` |
| 3개 | 3단 | D의 `three-cols`, M, L |
| 4개 | 2×2 | C |
| 5~7개 | 표 또는 세로 목록 | 표, N, E의 목록 |
| 8개 이상 | 줄여서 본문, 나머지는 부록 | 부록 표 |

**2. 화면 분할 패턴**

- **위 요약 + 아래 근거**: 지표 카드(F)나 요약(R) 위, 표·그래프 아래. 보고형 기본.
- **왼쪽 시각 + 오른쪽 설명(`split`)**: 그래프·표·사진이 주인공이고 해석이 2~4줄일 때.
- **좌우 대칭 비교**: 전후(V), 대안(S), 목표 대비(G). 양쪽 항목 순서와 크기를 맞춘다.
- **가운데 흐름**: 단계·절차·체계(D, I, K, T, U). 화살표 방향은 왼→오, 위→아래 하나로.

**3. 시선과 강조**

- 결론·강조 블록은 위쪽 또는 왼쪽에, 마무리 한 줄(`band`·`ask`)은 맨 아래에 둔다.
- 색을 채운 강조 블록(`metric primary`, `summary-key`, `band`, `total-band`)은 쪽당 두 개까지. 초점이 여럿이면 아무것도 강조되지 않는다.
- 같은 쪽의 카드는 크기·글자 크기·정렬을 맞춘다(격자 배치는 높이가 자동으로 맞는다).
- 강조를 빨강으로 하지 않는다. 빨강은 진행 중·예상 상태 표시에만 쓴다. 글 속 강조는 굵게(`<b>`), 주색 글자(`<em>`은 표지·핵심 메시지에서), 연한 바탕 표시(`<mark>`) 중 하나만 쓰고 쪽당 두세 곳까지. 강조할 곳이 많으면 강조를 늘리지 말고 나머지를 덜어낸다(설명 줄이기, `note`로 내리기).
- 색 면적은 흰 바탕·여백 6 : 주색(파랑) 3 : 강조색 1을 넘지 않게 본다. 파란 면이 쪽의 절반을 넘으면 강조 블록을 하나 줄인다(간지·띠형 표지 제외).

**4. 여백 균형(채움률)**

- 본문 채움률(블록이 차지한 높이 ÷ 본문 높이)은 60~95%가 적당하다. 검수 스크립트가 측정한다.
- 60% 미만이면 순서대로 고친다: `main`에 `v-center`·`v-spread` → 블록을 더 큰 유형으로 바꿈(예: 3단 글 → 지표 카드) → 앞뒤 쪽과 합침. 자료에 없는 내용으로 채우지 않는다.
- 95%를 넘으면 문장 압축 → 항목 줄이기 → 부록으로 보내기 → 쪽 나누기.

**5. 덱 전체의 리듬**

- 글 위주 쪽과 시각 위주 쪽(그래프·지표·체계도)을 번갈아 둔다. 같은 유형은 연속 세 쪽을 넘기지 않는다.
- 10쪽 이상이면 섹션마다 간지(W)를 둘 수 있고(쪽수에 포함), 핵심 메시지 쪽(X)은 전환점에 한두 번만 쓴다.
- 20쪽이 넘는 덱은 본문 쪽의 형식을 두세 가지로 좁혀 반복하고, 간지(W)·핵심 메시지(X)·밀도 1단계 쪽으로 호흡을 바꾼다. 쪽마다 다른 유형을 쓰면 오히려 산만하다.
- 첫 내용 쪽은 결론부터: 의사결정·보고형이면 R, 성과형이면 F, 소개형이면 B.

**6. 무엇으로 보여 줄지**

| 보여 줄 것 | 유형 |
|---|---|
| 규모·핵심 숫자 | F 지표 카드 |
| 목표 대비 달성 | G 성과 카드, H 막대 |
| 시간에 따른 변화 | P 추세 그래프(점 4개 이상), L 연도별 카드(3개 이하) |
| 항목·구간 비교 | Q 세로 막대 |
| 단계별 전환 | U 퍼널 |
| 구조·역할 | T 추진체계, B 개요 |
| 절차·흐름 | D 일정, I 단계, K 통합 흐름, N 일정표 |
| 바뀌는 점 | V 전후 비교 |
| 선택지 | S 대안 비교 |
| 결론·요청 | R 핵심 요약, X 핵심 메시지 |
| 여러 조건의 정확한 대조 | 표 |
| 현장·사례 | E 사진 |
| 연혁·주요 이력 | N 일정표(6행 이하), L 연도별 카드(3개 이하) |
| 언론 보도·외부 평가 | Z 언론 보도 |

도식은 다섯 구조 중 하나로 정한다. 구조를 먼저 고르고 유형을 고른다.

| 구조 | 내용 | 유형 |
|---|---|---|
| 나열 | 같은 무게의 항목 | `three-cols`, C, M |
| 대조 | 둘 이상을 같은 기준으로 비교 | V, S, G |
| 과정 | 순서가 있는 단계 | I의 `milestones`, D, N, U |
| 확장 | 하나가 여럿으로 퍼지거나 여럿이 하나로 모임 | T, K |
| 설명 | 대상 하나와 그 특징·근거 | B, R, `split` + `side` |

## 콘텐츠 밀도와 글자 크기 (4단계)

밀도는 **사용자가 정한다.** 한 쪽에 담을 양을 스킬이 제한하지 않는다. 사용자가 "크게, 적게"를 원하면 낮은 단계로, "한 쪽에 다 넣어", "보고서처럼 촘촘하게"를 원하면 높은 단계로 만든다. 단계는 **담는 양과 글자 크기를 함께** 정한다. 양이 많으면 글자를 작게, 적으면 크게 배정해 쪽을 넘치지 않으면서 목적에 맞는 읽기 거리를 만든다.

- 덱 기본값: `<div id="deck" data-density="3">`. 쪽마다 다르게 할 곳만 `<section class="sheet" data-density="1">`처럼 적는다(쪽 값이 덱 값보다 우선). 아무것도 적지 않으면 2단계.
- 표지·목차·간지·감사 쪽과 머리글·바닥글은 단계와 상관없이 같은 크기다(덱 전체의 통일감).
- 글자 크기는 CSS가 단계에 맞춰 자동으로 바꾼다(모든 본문 글자에 배율 `--k`를 곱함, 9pt 아래로는 줄이지 않음). 차트(Chart.js·ECharts)의 글자도 같이 바뀐다. 쪽 유형의 마크업은 그대로 쓴다.

| 단계 | 이름 | 글자 배율(본문 / 제목) | 본문 글자 크기 예 | 권장 분량(본문 글자·블록·표 행) | 어울리는 목적 |
|---|---|---|---|---|---|
| 1 | 여유 | 115% / 110% | 본문 17pt · 카드 수치 52pt · 제목 30pt | 100자 · 2개 · 표 없음 | 강연·행사·대형 화면, 핵심 메시지(X)·큰 지표(F) |
| 2 | 표준 | 100% / 100% | 본문 15pt · 표 13.5pt · 제목 27pt | 200자 · 3개 · 4행 | 대부분의 보고·설명 발표 |
| 3 | 상세 | 88% / 90% | 본문 13pt · 표 12pt · 제목 24pt | 350자 · 4개 · 7행 | 표·근거가 많은 보고, 회의 화면 공유 |
| 4 | 밀집 | 78% / 82% | 본문 12pt · 표 10.5pt · 제목 22pt | 600자 · 6개 · 12행 | 배포·인쇄 보고서, 한 장 요약, 부록 |

- **권장 분량은 기준이 아니라 안내다.** 넘어도 쪽을 넘치지 않으면 그대로 둔다. 실제로 지켜야 할 것은 "쪽을 넘치지 않음"(검수의 `overflow`) 하나다.
- 내용이 쪽을 넘치면 사용자의 의도를 먼저 따른다. ① 사용자가 양을 지키라고 했으면 단계를 하나 올리고(글자를 줄임) ② 그래도 넘치면 쪽을 나눈다. ③ 사용자가 크게 보이기를 원했으면 단계는 두고 문장 압축·항목 정리·부록으로 보낸다. 사용자 동의 없이 자료의 항목을 빼지 않는다.
- 반대로 내용이 적어 아래가 비면 단계를 낮춰 글자를 키운다(4 → 3 → 2 → 1). 그래도 비면 "레이아웃 설계 4"의 여백 규칙을 쓴다.
- 화면 발표에서 4단계(본문 12pt)는 회의실 뒷자리에서 읽기 어렵다. 사용자가 발표형으로 고르고 4단계가 필요해지면 그 쪽만 4단계로 두고, 답변에 "화면에서 작게 보일 수 있는 쪽"으로 알린다(만들지 않는 것은 아니다).
- 사용자가 글자 크기를 숫자로 말하면("본문 14pt로", "조금만 더 크게") 단계 대신 배율을 직접 준다: 덱 전체 `<div id="deck" style="--k:1.05">`, 한 쪽 `<section class="sheet" style="--k:.95">`. 본문 15pt × 배율 = 실제 크기.

| 사용자가 고른 쓰임 | 덱 기본 단계 | 쪽별 조정 |
|---|---|---|
| 발표형(글 적게·크게) | 1 | 표·그래프 쪽만 2 |
| 표준 | 2 | 결론·전환 쪽 1, 표 많은 쪽 3 |
| 상세 | 3 | 핵심 메시지 쪽 1~2 |
| 배포·보고서형(작게·촘촘하게) | 4 | 요약 쪽 3, 부록 4 |

- **작성 지원**: 편집 모드에서 쪽 오른쪽 위에 `밀도 3 상세 · 글자 88% · 312자` 배지가 보인다. 내용이 실제로 쪽을 넘칠 때만 빨갛게 바뀌고, 권장 분량과의 차이는 배지에 마우스를 올리면 보인다. 배지는 알림만 하며 눌러도 단계가 바뀌지 않는다. 배지는 발표 화면·인쇄에는 나오지 않는다.

## 쪽 유형 카탈로그

쪽 틀(모든 내용 쪽 공통):

```html
<div class="sheet-wrap"><section class="sheet" id="p2" aria-label="2쪽: 결론 문장">
<header><div class="section-lockup"><b class="section-number">01</b><span class="section-name">섹션명</span></div><span class="page-context">쪽 맥락</span></header>
<h2>결론 문장</h2>
<main>…본문 유형…</main>
<footer><span>포항테크노파크 · 자료 제목</span><span>02 / 12</span></footer></section></div>
```

**A. 표지** (틀 없이) — 세 가지 형태 중 하나. 발표자·소속, 문서 구분(`cover-tag`: 내부 검토 / 외부 공유), 일자는 입력된 것만 넣고 없는 칸은 지운다.

- **기관명은 표지에 한 번만.** 로고를 넣으면 기관명 글자(`cover-top` 오른쪽, `who`의 소속 등)를 따로 쓰지 않는다. `cover-top`에는 자료 종류와 일자만, `who`에는 발표자가 입력된 경우만 쓴다.
- 표지가 덱의 첫인상이다. 밋밋하면 아래 "표지 장면"으로 상징 하나를 담은 배경을 넣는다(사진이 있으면 `has-art`).

- **A1 기본형** `sheet cover` — 보고·설명 자료. 목차 쪽(Y)이 없을 때만 섹션 안내(`cover-route`)를 넣고, 목차 쪽이 있으면 넣지 않는다(목차와 중복)
- **A2 간결형** `sheet cover simple` — 섹션 안내 없이 제목을 크게. 짧은 자료(내용 5쪽 이하)·대외 인사·행사
- **A3 띠형** `sheet cover stripe` — 왼쪽 파란 면에 기관·일자·발표자, 오른쪽에 제목. 행사·대외 발표·제안 발표. 목차 쪽이 없으면 오른쪽 아래에 섹션 안내를 넣어도 된다
- 목차 쪽이 있는 덱에서는 표지의 섹션 안내가 CSS로 자동으로 숨겨지지만, 마크업에도 넣지 않는다
- 사용자가 배경 이미지를 주면 A1·A2에 `has-art`를 더한다

```html
<!-- A1 기본형 (로고는 "로고 (CI)" 참고. 로고 파일이 없으면 img 자리에 기관명 글자) -->
<div class="sheet-wrap"><section class="sheet cover" id="p1" aria-label="1쪽: 표지"><div class="cover-top"><span>자료 종류(예: 성과보고)</span><span>2026. 11. 04.</span></div><div class="cover-label">관련 기관·행사명<span class="cover-tag">외부 공유</span></div><h1>사업명 앞부분<br><em>강조할 뒷부분</em></h1><div class="cover-sub">부제 첫 줄<br>부제 둘째 줄</div><div class="cover-route"><div><b>01</b><strong>섹션1</strong><span>하위 키워드</span></div><i>→</i><div><b>02</b><strong>섹션2</strong><span>하위 키워드</span></div><i>→</i><div><b>03</b><strong>섹션3</strong><span>하위 키워드</span></div></div><div class="cover-bottom"><span class="who"><b>발표자 성명 직위</b>소속 부서</span><img class="logo" src="data:image/png;base64,…" alt="(재)포항테크노파크"></div></section></div>
<!-- A2 간결형 -->
<div class="sheet-wrap"><section class="sheet cover simple" id="p1" aria-label="1쪽: 표지"><div class="cover-top"><span>자료 종류</span><span>2026. 11. 04.</span></div><div class="cover-label">관련 기관·행사명</div><h1>사업명 앞부분<br><em>강조할 뒷부분</em></h1><div class="cover-sub">부제 한 줄</div><div class="cover-bottom"><span class="who"><b>발표자 성명 직위</b>소속 부서</span><img class="logo" src="data:image/png;base64,…" alt="(재)포항테크노파크"></div></section></div>
<!-- A3 띠형 -->
<div class="sheet-wrap"><section class="sheet cover stripe" id="p1" aria-label="1쪽: 표지"><div class="cover-side"><img class="logo cs-logo" src="data:image/png;base64,…(logo-koen-v-white)" alt="(재)포항테크노파크"><span class="cs-date">2026. 11. 04.</span><span class="cover-tag">외부 공유</span><div class="cs-who"><b>발표자 성명</b>직위 · 소속 부서</div></div><div class="cover-main"><div class="cover-label">관련 기관·행사명</div><h1>사업명 앞부분<br><em>강조할 뒷부분</em></h1><div class="cover-sub">부제 한 줄</div></div></section></div>
```

**표지 장면** (선택) — 배경 그림이 없어 표지가 밋밋할 때, 주제를 상징하는 단순한 배경 하나와 느린 움직임 하나를 넣는다. 표지(`cover`)에 `data-scene`만 주면 JS가 그림을 넣는다(마크업 추가 없음). 색은 그 덱의 주색을 따른다.

| `data-scene` | 그림 | 움직이는 것(하나) | 어울리는 주제 |
|---|---|---|---|
| `sea` | 하늘·수평선·떠오르는 해·바다 | 물결선 두 줄이 천천히 흐름 | 지역·도시 소개, 해양·항만·관광, 새 출발 |
| `rise` | 위로 오르는 곡선 하나와 끝점 | 끝점이 숨 쉬듯 커졌다 작아짐 | 성과·실적·성장 보고 |
| `geo` | 겹친 원 세 개와 중심점 | 바깥 호 하나가 아주 천천히 돎 | 기술·연구·혁신 |
| `lines` | 가는 선 34개가 아래쪽에 겹친 물결(주색 → 포인트 색 → 주색) | 선 묶음이 아주 천천히 옆으로 흐름 | 데이터·연결·흐름, 간지 배경 |

```html
<div class="sheet-wrap"><section class="sheet cover simple" data-scene="sea" id="p1" aria-label="1쪽: 표지"><div class="cover-top"><span>자료 종류</span><span>2026. 11. 04.</span></div><div class="cover-label">관련 기관·행사명</div><h1>제목 앞부분<br><em>강조할 뒷부분</em></h1><div class="cover-sub">부제 한 줄</div><div class="cover-bottom"><span class="who"><b>발표자 성명 직위</b></span><img class="logo" src="data:image/png;base64,…(logo-ko-h-white)" alt="(재)포항테크노파크"></div></section></div>
```

- 간결형 표지(A2)와 함께 쓴다. 제목은 왼쪽, 그림은 오른쪽이라 글자를 가리지 않는다.
- `sea`는 아래쪽이 바다라 `cover-bottom`이 흰 글자가 된다. 로고는 **흰색판**(`logo-ko-h-white` 등)을 쓴다. `rise`·`geo`는 기본 로고.
- 감사 쪽에 같은 `data-scene`을 주면 같은 그림이 **멈춘 채로** 나온다(수미상관). 간지(`divider`)에도 쓸 수 있다.
- 움직임은 발표 화면·보기 화면에서만 돈다. 편집 중·인쇄·움직임 줄이기 설정에서는 멈춘 한 장면이다.
- **단순하게 유지한다.** 장면은 표지·간지·감사 쪽에만 쓰고 내용 쪽에는 넣지 않는다. 표지에는 장면 하나만 쓰고, 배경과 상관없는 움직임이나 장식(제목·로고 말고)을 더하지 않는다. 빠르거나 깜박이는 움직임, 글자 위를 지나가는 움직임은 쓰지 않는다.
- **배경 효과 모음(보관용)**: `assets/extras/cover-motifs.js`·`cover-motifs.css`에 물결선(`wave`)·궤도(`orbit`)·연결망(`net`) 캔버스 움직임을 보관해 두었다. 기본 덱에는 넣지 않는다. **배경 그림(장면 또는 사용자 사진)과 어울리는 배경 효과일 때만** 사용자가 원하면 쓴다. 예: 바다 사진 위 물결선, 연구소·가속기 사진 위 궤도, 산업단지 야경 위 연결망. 배경 없이 효과만 쓰지 않고, 쓰면 그 표지의 장면 움직임은 끈다(움직임은 한 종류). 쓰는 법은 파일 머리말에 있다.
- 사용자가 배경 사진을 주면 장면 대신 `has-art`로 사진을 쓴다(둘을 함께 쓰지 않는다).

**Y. 목차** (`sheet agenda-page`) — 내용 쪽이 6쪽 이상이거나 섹션이 3개 이상이면 표지 바로 뒤에 둔다. 5쪽 이하면 두지 않는다(필요하면 A1 표지의 섹션 안내로 흐름만 보여 준다). 목차 쪽을 두면 표지에는 섹션 안내를 넣지 않는다. 섹션 번호·이름은 각 쪽 머리글·표지 `cover-route`와 같게, 쪽 범위는 실제 쪽 번호와 맞춘다. 항목을 누르면 그 쪽으로 이동한다.

```html
<div class="sheet-wrap"><section class="sheet agenda-page" id="p2" aria-label="2쪽: 목차"><div class="agenda-top"><span>목차</span><span>자료 제목</span></div><main class="agenda"><a href="#p3"><b>01</b><div><strong>섹션1 이름</strong><span>하위 주제 · 하위 주제</span></div><em>3–4쪽</em></a><a href="#p5"><b>02</b><div><strong>섹션2 이름</strong><span>하위 주제 · 하위 주제</span></div><em>5–7쪽</em></a><a href="#p8"><b>03</b><div><strong>섹션3 이름</strong><span>하위 주제</span></div><em>8–9쪽</em></a></main><footer><span>포항테크노파크 · 자료 제목</span><span>02 / 10</span></footer></section></div>
```

**B. 개요** — 소개 박스 + 사실 3칸 + 참여기관 줄

```html
<div class="intro"><span class="eyebrow">사업 개요</span><h3>사업명 한 줄</h3><p>목적 한 줄</p></div>
<div class="facts"><div class="fact"><span>사업기간</span><strong>2024–2028년</strong><p>보충 한 줄</p></div><div class="fact"><span>대상</span><strong>값</strong><p>보충</p></div><div class="fact"><span>주관·전문기관</span><strong>값</strong><p>보충</p></div></div>
<div class="partners"><span class="eyebrow">수행기관</span><div>기관A <i>+</i> 기관B<br>기관C <i>+</i> 기관D</div></div>
<div class="bottom-line">보조 설명 한 줄</div>
```

**C. 개선·추진 카드 2×2** — 항목 4개(홀수면 3개)와 요약 밴드

```html
<div class="improve-grid"><article class="improve"><div class="improve-top"><span>01</span><span class="status done">시행중</span></div><h3>제목</h3><p>설명 두 줄 이내</p></article>…<article class="improve future"><div class="improve-top"><span>04</span><span class="status planned">추진 계획</span></div><h3>제목</h3><p>설명</p></article></div>
<div class="band"><b>요약어</b><span>항목 · 항목 · 항목</span></div>
```

**D. 일정·운영** — 시간 흐름 + 핵심 문구 + 3열 설명

```html
<div class="day-flow"><div><time>10:00–13:00</time><b>오전</b></div><div class="lunch"><time>13:00–14:00</time><b>점심</b></div><div><time>14:00–17:00</time><b>오후</b></div></div>
<div class="callout"><b>핵심 문구</b><span>보조 한 줄</span></div>
<div class="three-cols"><article class="plain"><span class="eyebrow">분류</span><h3>제목</h3><p>줄1<br>줄2<br>줄3</p></article>…(3칸)</div>
```

**E. 현장 사진 + 점검** — 사진은 사용자가 준 파일만. 사진이 없으면 이 유형 대신 C 또는 D를 쓴다. 이미지는 base64 data URI로 내장해 파일 하나로 배포되게 한다(아래 "이미지 내장").

```html
<div class="tour"><figure><img src="data:image/jpeg;base64,…" alt="설명"><figcaption>사진 설명</figcaption></figure><div class="tour-list"><article><span>01</span><div><h3>제목</h3><p>줄1<br>줄2</p></div></article>…(3개)</div></div>
<div class="learning"><b>확인 → 기록 → 반영</b><p>한 줄 설명</p></div>
```

**F. 핵심 지표 + 표** — 지표 3장(목표·확정·예상) 후 표, 아래 주석

```html
<div class="metrics"><article class="metric"><span>목표</span><strong>240<small>명</small></strong><p>구성 내역</p></article><article class="metric primary"><span>완료 · 집계</span><strong>261<small>명</small></strong><p>구성 내역</p></article><article class="metric forecast"><span>진행중 · 예상</span><strong>60<small>명</small></strong><p>구성 내역</p></article></div>
<table><thead><tr><th>구분</th><th>대상</th><th>인원</th><th>집계</th><th>예상</th></tr></thead><tbody><tr><td><span class="state complete">완료</span></td><td>…</td><td>…</td><td><b>…</b></td><td>—</td></tr><tr class="tint"><td><span class="state live">진행중</span></td>…</tr><tr class="total"><td colspan="2">합계</td>…</tr></tbody></table>
<div class="note">추정치 · 최종 수치는 종료 후 확정</div>
```
표 열이 둘째 칸부터 가운데 정렬이다. 긴 글 칸에는 `class="left"`를 준다. 이 유형은 높이가 빠듯하므로 표 행은 합계 포함 4행 이내.

**G. 목표 대비 달성** — 두 칸 성과 카드 + 합계 밴드

```html
<div class="outcomes"><article class="outcome projected"><div class="outcome-top"><h3>대상A</h3><span class="status pending">초과달성 전망</span></div><div class="outcome-num"><strong>116</strong><span>/ 목표 100명</span></div><div class="outcome-label">산식 한 줄(완료 56명 + 진행중 예상 60명)</div><div class="outcome-result"><div><span>예상 달성률</span><b>116%</b></div><div><span>목표 대비</span><b>16명 초과 가능</b></div></div></article><article class="outcome">…(확정 카드: status done)</article></div>
<div class="total-band"><span>전체 전망</span><b>321명</b><p>목표 240명 대비 <strong>81명 초과 가능</strong></p></div>
```

**H. 막대 카드** — 달성률을 막대로(두 칸)

```html
<div class="target-grid"><div class="target"><span class="status done">초과달성</span><h3>대상A <strong>146</strong>%</h3><div class="bar"><span style="width:100%"></span></div><p>산식 문장</p></div><div class="target focus"><span class="status pending">전망</span><h3>대상B <strong>116</strong>%</h3><div class="bar"><span style="width:48%"></span><i style="width:52%"></i></div><p>확정(실선) + 예상(빗금)</p></div></div>
```

**I. 과정표 + 단계** — 열 5개 표와 3단계 흐름(`milestones`)

```html
<table><thead><tr><th>상태</th><th class="left">과정</th><th>기간</th><th>인원</th><th>예상</th></tr></thead><tbody><tr><td><span class="state live">진행중</span></td><td class="left"><b>과정명</b><span class="row-note">66시간</span></td><td>10.21.–11.4.</td><td>8명</td><td><b>8명</b></td></tr>…<tr class="total">…</tr></tbody></table>
<div class="milestones"><div><b>단계1</b><span>설명</span></div><i>→</i><div><b>단계2</b><span>설명</span></div><i>→</i><div><b>단계3</b><span>설명</span></div></div>
<div class="note">주석</div>
```

**J. 수요 연계 기획안** — 배너 + 가설·변경점·성공기준 보드

```html
<div class="banner"><span class="status pending">↻ 진행 중</span><div><span>분류</span><strong>대상 기관·기업명</strong></div><p>설명<br>두 줄</p></div>
<div class="board dashed"><div class="experiment-top"><div><span class="eyebrow">분류</span><h3>보드 제목</h3></div><span class="status planned">◇ 세부 추진안</span></div><div class="experiment-grid"><div><b>가설</b><p>…</p></div><div><b>변경점</b><p>…</p></div><div><b>성공기준</b><p>…</p></div></div><div class="experiment-meta"><p><b>대상군</b> …</p><p><b>기간</b> …</p><p><b>규모</b> …</p></div><div class="next"><b>다음 실행</b><p>…</p></div></div>
```

**K. 수요 통합 흐름** — 입력 둘 → 통합 → 결과

```html
<div class="curriculum-simple"><div class="demand-inputs"><article><span class="eyebrow">분류</span><h3>입력1</h3><p>설명</p></article><article><span class="eyebrow">분류</span><h3>입력2</h3><p>설명</p></article></div><div class="demand-arrow"><span>통합</span><b aria-hidden="true">→</b></div><article class="curriculum-result"><span class="status planned">추진 방향</span><h3>결과<br>제목</h3><ul><li>항목</li><li>항목</li><li>항목</li></ul></article></div>
<div class="feedback"><b>운영 후 보완</b><span>한 줄</span></div>
```

**L. 연도별·구간별 수치** — 세 칸 + 목표 달성 밴드 + 사례 줄

```html
<div class="year-caption"><b>기준 제목</b><span>조사 기준일 2026. 10. 20.</span></div>
<div class="years"><article class="year"><div class="year-top"><h3>2024년</h3><span>구분</span></div><div class="year-count"><strong>57</strong><span>명</span></div><p>설명</p></article><article class="year">…</article><article class="year current"><div class="year-top"><h3>2026년</h3><span>구분</span></div><div class="year-count"><strong>10</strong><span>명</span></div><p><b>중간 집계</b> · 진행중</p></article></div>
<div class="target-band"><div><b>목표 달성률</b><p>산식 한 줄</p></div><strong>220<span>%</span></strong></div>
<div class="list-box"><b>주요 사례</b><p>사례A · 사례B · 사례C</p></div>
```

**M. 실행과제** — 3칸 + 닫는 밴드(마지막 내용 쪽)

```html
<div class="closing-grid"><article class="action"><span class="action-number">01</span><h3>과제명</h3><p><b>무엇을</b>내용</p><p><b>언제까지</b>시기</p><div class="action-foot">담당: 부서</div></article>…(3칸)</div>
<div class="band"><b>다음 점검</b><span>한 줄</span></div>
```

**N. 일정표(세로)** — 날짜 · 내용 · 상태 행. 연혁으로 쓸 때는 내용이 가장 많은 연도에 맞춰 칸을 정하고, 한 행의 사건은 두 개 이내로 줄인다(나머지는 부록). 상태 칸이 필요 없으면 `status`를 빼도 된다

```html
<div class="timeline"><article><time>’26.12.</time><div><h3>단계명</h3><p>내용</p></div><span class="status done">완료</span></article>…</div>
```

**O. 감사 쪽** (`sheet thanks`, 틀 없이)

```html
<div class="sheet-wrap"><section class="sheet thanks" id="pN" aria-label="N쪽: 감사합니다"><div class="thanks-top"><span>자료 제목</span><span>2026. 11. 04.</span></div><main class="thanks-main"><div class="thanks-rule" aria-hidden="true"></div><h2>감사합니다</h2><p>발표자 성명 · 소속 부서(입력된 경우만)</p></main><div class="thanks-bottom"><span>관련 기관·행사명</span><img class="logo" src="data:image/png;base64,…" alt="(재)포항테크노파크"></div></section></div>
```

**P. 추세 그래프** — 시간에 따른 변화(월·분기·연도). 점 4~8개. 실선은 확정, 점선은 예상

```html
<div class="trend"><svg viewBox="0 0 1000 300" aria-label="연도별 수료 인원 추세"><line class="gl" x1="0" y1="290" x2="1000" y2="290"/><line class="gl" x1="0" y1="165" x2="1000" y2="165"/><line class="gl" x1="0" y1="40" x2="1000" y2="40"/><polyline class="ln" points="125,240 375,170 625,90"/><polyline class="ln fc" points="625,90 875,60"/><circle class="pt" cx="125" cy="240" r="9"/><circle class="pt" cx="375" cy="170" r="9"/><circle class="pt" cx="625" cy="90" r="9"/><circle class="pt fc" cx="875" cy="60" r="9"/></svg>
<div class="trend-x"><div><b>57명</b>2024년</div><div><b>98명</b>2025년</div><div><b>146명</b>2026년</div><div class="fc"><b>165명</b>2027년(예상)</div></div></div>
<div class="note">축 기준 · 수료 인원(명) · 기준일 표기</div>
```
좌표는 계산해서 넣는다. 점 n개일 때 `x = (i + 0.5) × 1000 ÷ n`(아래 `trend-x` 칸 가운데와 맞음), `y = 290 − (값 − 축최소) ÷ (축최대 − 축최소) × 250`. 축최소는 보통 0. 값 글자는 SVG가 아니라 `trend-x`에 쓴다.

```python
vals=[57,98,146,165]; lo,hi=0,max(vals)*1.1; n=len(vals)
pts=[(round((i+.5)*1000/n),round(290-(v-lo)/(hi-lo)*250)) for i,v in enumerate(vals)]
```

**Q. 세로 막대(항목·구간 비교)** — 항목 3~7개. 높이는 `값 ÷ 최댓값 × 100%`. `mute`는 비교 기준, `fc`는 예상

```html
<div class="colchart"><div class="mute"><b>120건</b><i style="height:48%"></i></div><div><b>180건</b><i style="height:72%"></i></div><div><b>250건</b><i style="height:100%"></i></div><div class="fc"><b>230건</b><i style="height:92%"></i></div></div>
<div class="col-x"><span>목표</span><span>상반기</span><span>하반기</span><span>내년(예상)</span></div>
```

**R. 핵심 요약 · 결정 요청** — 첫 내용 쪽에 결론과 근거 3개, 요청 사항(의사결정·보고에 우선 사용)

```html
<div class="summary"><div class="summary-key"><span>결론</span><strong>결론 문장<br>두 줄 이내</strong></div><div class="summary-why"><article><b>1</b><div><h3>근거 제목</h3><p>한 줄 설명</p></div></article><article><b>2</b>…</article><article><b>3</b>…</article></div></div>
<div class="ask"><b>요청 사항</b><span>결정·승인이 필요한 내용 한 줄</span></div>
```

**S. 대안 비교** — 대안 2~3개를 같은 기준으로. 권고안은 `rec` + `status done`. 기준 항목 수와 순서를 카드마다 같게

```html
<div class="options"><article class="option"><div class="option-top"><span>A안</span><span class="status planned">검토</span></div><h3>대안 이름</h3><p>한 줄 요약</p><dl><dt>비용</dt><dd>…</dd><dt>기간</dt><dd>…</dd><dt>효과</dt><dd>…</dd><dt>위험</dt><dd>…</dd></dl></article><article class="option rec"><div class="option-top"><span>B안</span><span class="status done">권고안</span></div>…</article></div>
<div class="band"><b>권고 근거</b><span>한 줄</span></div>
```

**T. 추진체계** — 주관 → 참여기관(2~4개, `--n`에 개수) → 수혜·수요 대상

```html
<div class="org"><div class="org-top"><span>총괄·주관</span><strong>기관명</strong></div><div class="org-line"></div><div class="org-row" style="--n:3"><div><strong>기관A</strong><span>역할 한 줄</span></div><div><strong>기관B</strong><span>역할</span></div><div><strong>기관C</strong><span>역할</span></div></div><div class="org-base"><b>수혜 대상</b>대상 설명</div></div>
```

**U. 단계 전환(퍼널)** — 신청 → 참여 → 수료 → 취업처럼 단계별 인원과 전환율. 막대 높이는 첫 단계 대비 비율. 전환율 아래에 분자·분모를 쓴다

```html
<div class="funnel"><div class="st"><span>신청</span><strong>420<small>명</small></strong><div class="bx"><i style="height:100%"></i></div></div><div class="rate"><b>67%</b>280 ÷ 420</div><div class="st"><span>참여</span><strong>280<small>명</small></strong><div class="bx"><i style="height:67%"></i></div></div><div class="rate"><b>93%</b>261 ÷ 280</div><div class="st"><span>수료</span><strong>261<small>명</small></strong><div class="bx"><i style="height:62%"></i></div></div><div class="rate"><b>—</b>집계 중</div><div class="st fc"><span>취업</span><strong>집계 중</strong><div class="bx"><i style="height:0"></i></div></div></div>
<div class="note">전환율 = 다음 단계 인원 ÷ 이전 단계 인원 × 100 · 기준일</div>
```

**V. 전후 비교(현행 → 개선)** — 바뀌는 점 3~5개를 같은 순서로 양쪽에

```html
<div class="ba"><div class="before"><span class="eyebrow">현행</span><ul><li>…</li><li>…</li><li>…</li></ul></div><b aria-hidden="true">→</b><div class="after"><span class="eyebrow">개선</span><ul><li>…</li><li>…</li><li>…</li></ul></div></div>
<div class="band"><b>적용 시점</b><span>…</span></div>
```

**W. 섹션 간지** (`sheet divider`, 틀 없이) — 10쪽 이상일 때 섹션 시작마다. 머리글·바닥글 없음

```html
<div class="sheet-wrap"><section class="sheet divider" id="p4" aria-label="4쪽: 02 대응 전략"><div class="div-num">02</div><div class="div-body"><span>섹션 한 줄 설명</span><h2>섹션 이름</h2><ol class="div-list"></ol></div></section></div>
```

- `<ol class="div-list"></ol>`를 비워 두면 JS가 그 섹션의 쪽 번호와 제목(h2)으로 채운다(다음 간지·감사 쪽 전까지). 누르면 그 쪽으로 간다. 간지가 그 장의 목차가 되므로 다룰 것을 따로 적지 않는다. 직접 쓰고 싶으면 `<ul><li>…</li></ul>`를 쓴다.
- 발표 중 간지로 들어가고 나올 때는 확대 전환이 된다(덱이나 그 쪽에 `data-transition`을 따로 주면 그 값, 덱이 `none`이면 전환 없음).
- 간지에도 `data-scene="lines"`(선 물결)를 줄 수 있다. 표지와 같은 장면을 쓰면 덱의 통일감이 생긴다.

**X. 핵심 메시지** — 큰 문장 하나(발표 전환점·결론 강조). 덱당 1~2쪽만. `main`에 그대로

```html
<div class="statement"><blockquote>핵심 문장 앞부분<br><em>강조할 뒷부분</em></blockquote><p>뒷받침 한 줄</p></div>
```

**Z. 언론 보도** — 보도 1~3건을 기사 스크랩처럼. 사용자가 준 기사(파일·본문·주소)만 쓴다. 언론사명·보도일·제목은 원문 그대로, 본문은 핵심 문장만 두세 줄 발췌하고 따옴표 안 글자를 고치지 않는다. 대표 기사 하나는 `lead`. 언론사 로고는 사용자가 준 파일만 쓰고 없으면 글자로 둔다. 기사 화면 캡처 이미지는 붙이지 않는다

```html
<div class="press"><article class="clip lead"><div class="clip-head"><b>언론사명</b><time>2026. 10. 20.</time></div><h3>기사 제목 원문 그대로</h3><p>핵심 문장 발췌 두세 줄</p></article><article class="clip"><div class="clip-head"><b>언론사명</b><time>2026. 9. 3.</time></div><h3>기사 제목</h3><p>발췌</p></article></div>
<div class="note">출처: 각 언론사 보도(보도일 표기) · 본문은 원문 발췌</div>
```

**보조 배치(어느 유형과도 조합)**

- `split` — 왼쪽 시각 요소(표·그래프) 6 : 오른쪽 설명 4. `split even`은 5:5, `split rev`는 4:6. 오른쪽 설명은 `side` 상자로.
- `main` 세로 배치 — 내용이 적어 아래가 비면 `<main class="v-center">`(가운데) 또는 `<main class="v-spread">`(위아래로 고르게 벌림)을 준다.

유형을 섞어 쓰되 같은 유형을 연속 세 쪽 이상 반복하지 않는다. 자료의 성격에 맞는 유형이 없으면 가장 가까운 유형의 구성 요소(`intro`, `band`, `note`, 표, 카드)를 조합한다. 새 클래스가 필요하면 `assets/deck.css`는 고치지 말고 `<style>` 안 `/*DECK_CSS*/` 뒤에 덧붙이되 색은 기존 변수만 쓴다. 덧붙이는 CSS의 글자 크기는 `font-size:calc(14pt*var(--k,1))`처럼 밀도 배율을 곱해 써야 단계에 따라 함께 커지고 작아진다.

## 발표 효과 (선택)

화면에서 발표할 때만 움직이는 기능이다. 화려해 보이는 것은 기술보다 연출에서 나온다(차례로 나타나기, 감속 곡선, 흐림에서 선명해지는 사진, 배경 영상). **기본은 넣지 않는다.** 시안 선택 질문 3에서 고르거나 사용자가 요청할 때만 넣는다. 화면 크기 맞춤(어느 모니터·프로젝터에서도 비율을 유지하며 꽉 차게)은 기본 기능이라 따로 넣을 것이 없다. 인쇄·PDF와 편집 모드에서는 효과 없이 최종 모습으로 보인다. 운영체제의 '움직임 줄이기'가 켜져 있으면 움직임 없이 바로 보인다.

| 효과 | 넣는 법 | 발표 중 동작 | 쓰는 곳·한도 |
|---|---|---|---|
| 순차 등장 | 요소에 `data-step="1"`·`"2"`… (같은 번호는 함께) | →·Space·클릭마다 번호 순으로 나타남. 다 나오면 다음 쪽, ←는 한 단계씩 되돌림 | 근거 카드·단계·결론처럼 말하며 하나씩 보여 줄 때. 쪽당 4단계 이하, 표 안의 행에는 쓰지 않음 |
| 숫자 올라가기 | 숫자 요소에 `data-count` (예 `<strong data-count>261<small>명</small></strong>`) | 그 쪽(또는 그 단계)이 나타날 때 0부터 올라감. 끝나면 원래 글자 그대로 | 핵심 숫자(지표 카드·막대 값). 쪽당 3개 이하, 표 안의 숫자에는 쓰지 않음 |
| 호버 강조 | 카드 묶음에 `hover-focus` 클래스 (예 `<div class="options hover-focus">`) | 마우스를 올린 카드만 선명, 나머지는 흐림 | 대안 비교(S)·2×2 카드(C)·3단 카드. 질의응답 때 짚어 가며 설명할 때 |
| 타이머 쪽 | 아래 "타이머 쪽" 마크업 | 시작·멈춤, ±1분, 입력(10분 · 30초 · 11:05). 발표 중 Space 시작·멈춤, ↑↓ 1분. 끝나면 빨간 숫자와 짧은 알림음 | 워크숍·교육의 쉬는 시간, 발표 시간 관리. 알림음을 끄려면 `data-sound="off"` |
| 개체 효과 | 요소에 `data-anim="fade·up·left·right·zoom·blur·wipe·pulse"` (+ `data-delay`·`data-dur` 밀리초) | 나타나기·올라오기·왼쪽에서·오른쪽에서·확대·흐림→선명·닦아내기, 강조 `pulse`(두근). `data-step`이 있으면 그 클릭에, 없으면 쪽이 나타날 때 실행 | 쪽당 3개 이하. 같은 쪽에서는 효과 종류를 하나나 둘로 맞춘다 |
| 쪽 전환 | 쪽(`section.sheet`)에 `data-transition="none·fade·slide·zoom·up·wipe"` | 그 쪽으로 넘어갈 때의 전환. 덱 기본(`#deck`의 `data-transition`)보다 우선 | 덱 기본 하나를 정하고, 간지·핵심 메시지처럼 장면이 바뀌는 쪽만 다르게 |
| 자동 연출 | `<div id="deck" data-fx="enter bars photo">`(필요한 것만) | `enter` 쪽이 바뀔 때 제목·본문 블록이 차례로 미끄러지듯 등장(감속 곡선) · `bars` 막대·퍼널이 0에서 차오름 · `photo` 사진이 흐림에서 선명해짐 | 덱 전체에 한 번 정한다. 쪽마다 다른 효과를 섞지 않는다. `data-step` 요소는 클릭 순서를 따른다 |
| 배경 영상 | 아래 "배경 영상" 마크업 | 표지·마무리 쪽에서 소리 없는 MP4를 반복 재생. 화면에 보일 때만 재생, 다른 탭이나 다른 쪽이면 멈춤 | **사용자가 준 영상만**. 표지·감사 쪽에만, 덱에 한두 개 |
| 상세 보기 | 아래 "상세 보기" 마크업 | 버튼을 누르면 **그 쪽 안에서** 흐린 막 위에 상세 카드가 떠오름(발표 화면 비율·글꼴 그대로, 옆으로 나가지 않음). 닫기·Esc·바깥 클릭, 쪽을 넘기면 닫힘 | 질의응답용 보충 자료. 쪽당 하나. 인쇄에 나오지 않으므로 판단에 필요한 내용은 본문이나 부록에 둔다 |
| 유리 패널 | 글 묶음에 `glass` 클래스 | 뒤의 영상·사진을 흐리게 비치는 반투명 판 | 배경 영상·배경 그림 위의 글에만. 인쇄에서는 흰 판 |
| 참여형 계산기 | 아래 "참여형 계산기" 마크업 | 막대를 움직이면 결과 숫자와 칸이 바로 바뀜 | 청중이 직접 값을 바꿔 보는 설명. **자료에 있는 산식만** 쓰고 산식을 옆에 적는다 |

**타이머 쪽** (`sheet timer-page`, 틀 없이)

```html
<div class="sheet-wrap"><section class="sheet timer-page" id="pN" aria-label="N쪽: 쉬는 시간"><div class="timer" data-min="10"><span class="timer-label">쉬는 시간</span><div class="timer-digits">10:00</div><p class="timer-sub">다음 순서 · 질의응답</p><div class="timer-ctl"><button type="button" class="go" data-t="go">시작</button><button type="button" data-t="minus">−1분</button><button type="button" data-t="plus">+1분</button><button type="button" data-t="reset">처음으로</button><input class="timer-in" placeholder="10분 · 30초 · 11:05" aria-label="시간 입력 후 Enter"></div></div></section></div>
```

**참여형 계산기** — `data-formula`는 숫자·`v`(막대 값)·`+ - * / ( )`만 쓸 수 있다. `data-cells`는 칸 수(최대 400, 칸 하나 = 결과 1), `--cols`는 한 줄 칸 수, `data-round`는 결과의 소수 자리.

```html
<div class="split"><div class="sim" data-formula="v*250/24" data-cells="100" data-round="0" style="--cols:20"><label>하루에 줄이는 회의 시간 <output data-v>1</output>시간</label><input type="range" min="0" max="4" step="0.5" value="1" aria-label="하루에 줄이는 회의 시간"><div class="sim-result"><strong data-r>10</strong><span>일 / 1년</span></div><div class="sim-grid" aria-hidden="true"></div></div><div class="side"><h3>계산식</h3><p>줄인 시간 × 근무일 250일 ÷ 24시간</p></div></div>
```

**사용자가 직접 지정하기** — 완성된 파일의 편집 모드 아래 막대에서 고른다. 개체를 클릭해 고른 뒤 **효과**(효과 없음·나타나기·올라오기·왼쪽에서·오른쪽에서·확대·흐림→선명·닦아내기·강조: 두근)와 **순서**(쪽과 함께·클릭 1~5)를 고르면 그 자리에서 한 번 미리 보여 준다. **전환**은 지금 쪽(고른 개체가 있는 쪽)의 화면 전환이고, **모든 쪽** 버튼은 고른 전환을 덱 전체 기본으로 바꾼다. 효과·순서가 붙은 개체는 편집 모드에서 점선 테두리로 보인다. 되돌리기(Ctrl+Z)가 되고, 저장하면 파일에 남는다. 사용자가 "3쪽은 확대 전환", "결론 상자는 클릭하면 올라오게"처럼 말로 요청하면 같은 속성으로 넣는다.

**배경 영상** (표지 A1·A2, 감사 쪽에 `has-video`를 더한다. 글은 왼쪽에 두고, 필요하면 `glass` 판 위에 올린다)

```html
<div class="sheet-wrap"><section class="sheet cover simple has-video" id="p1" aria-label="1쪽: 표지"><video class="bg-video" src="cover.mp4" muted loop playsinline preload="metadata" aria-hidden="true"></video>…표지 내용…</section></div>
```

- 영상은 사용자가 준 MP4만 쓴다. 소리는 늘 끈다(`muted`). 10~15초, 1280px 폭, 5MB 이하가 좋다. FFmpeg가 있으면 줄여서 쓴다: `ffmpeg -i 원본.mp4 -an -t 15 -vf scale=1280:-2 -c:v libx264 -crf 28 -preset slow -movflags +faststart cover.mp4`(`-an`이 소리 제거).
- 파일 하나로 배포하려면 `src="data:video/mp4;base64,…"`로 내장한다(영상 크기의 약 1.33배가 늘어난다). 10MB가 넘으면 내장하지 말고 HTML과 같은 폴더에 두고(`src="cover.mp4"`) 두 파일을 함께 전달한다고 알린다.
- 인쇄·PDF에서는 영상이 빠지고 흰 바탕이 된다. 움직임 줄이기 설정이면 재생하지 않는다.

**상세 보기** (버튼은 본문에, `data-drawer`가 가리키는 `dialog`는 그 쪽 `section.sheet`의 바로 아래(`</main>` 뒤)에 둔다. 쪽 크기 안에서 열리므로 카드 내용은 표 8행·글 6줄 안팎까지로 한다)

```html
<main>…본문… <button type="button" class="more" data-drawer="d-p5">근거 자세히 보기</button></main>
<dialog class="drawer" id="d-p5" aria-label="근거 자세히 보기"><div class="drawer-head"><b>패널 제목</b><button type="button" class="drawer-x">닫기</button></div><div class="drawer-body">…표·설명(자료에 있는 내용만)…</div></dialog>
```

**반영하지 않은 것**
- 화면 크기에 따라 글자 크기가 바뀌는 방식(`clamp()`·`aspect-ratio`): 이 스킬은 쪽 크기를 고정하고 화면에 맞춰 통째로 확대·축소한다. 그래야 화면·인쇄·PDF가 똑같이 나온다. 결과(어느 화면에서도 비율 유지)는 같다.
- 물결·녹아내림 같은 화면 효과, 쪽 넘김 효과음, 3D 회전은 넣지 않는다. 공공기관 보고·심사 자리에서 내용보다 눈에 띄고, 발표 PC·회의실 음향에 따라 결과가 달라진다. 사용자가 꼭 원하면 이 스킬 밖의 별도 작업으로 안내한다.

## 모션 (카메라 전환·줌·이어지는 개체, 선택)

발표자료를 **한 편의 모션그래픽처럼** 움직이게 한다. 쪽을 낱장으로 바꾸지 않고, 카메라가 하나의 지면 위를 움직이며 앞 장면의 개체가 다음 장면으로 이어진다. "모션 넣어줘", "카메라 전환", "줌", "영상처럼"이라고 요청할 때 넣는다(기본은 넣지 않는다). 외부 도구 없이 브라우저 기능만 쓰고, 발표 화면에서만 움직인다. 보기·편집·인쇄·PDF는 그대로다.

**원칙** (prompt-motion.com에 공개된 모션그래픽 제작 지침을 발표자료에 맞게 정리)
- **장면은 앞 장면에서 나온다.** 이어지는 숫자·번호·선이 자리와 크기를 바꾸며 넘어간다. 이어질 것이 없는 쪽에 억지로 만들지 않는다.
- **카메라 방식은 덱에 하나.** 쪽마다 다른 전환을 섞지 않는다. 예외는 장면이 크게 바뀌는 한두 쪽(`data-transition`).
- **글자가 주인공.** 반짝임·입자·흔들림·튕김·색 번짐·효과음을 넣지 않는다. 움직임은 1초 안팎으로 끝난다.
- **발표 순서를 따른다.** 줌과 등장은 말하는 순서대로 클릭에 맞춘다.

**카메라 방식**

| 값 | 움직임 | 어울리는 자료 |
|---|---|---|
| `track` (기본) | 하나의 긴 지면을 옆(같은 섹션)·아래(다음 섹션)로 이동 | 보고·성과·설명 |
| `dolly` | 앞으로 다가가 다음 장면으로, 뒤로 가면 물러남 | 제안·비전·홍보 |
| `orbit` | 입체로 돌아 옆면의 다음 쪽을 봄 | 행사·기술·제품 |
| `canvas` | 물러났다가 지면을 가로질러 다시 다가감(가장 큼) | 교육·구조 설명 |

사용자가 카메라를 말하지 않으면 묻지 않고 **`track` · `standard`**로 넣고, 최종 답변의 "기본값으로 정한 항목"에 적는다. 다른 카메라는 사용자가 이름이나 느낌("다가가는", "입체로", "크게 움직이는")을 말할 때만 쓴다. 세기는 `calm`(차분) · `standard` · `bold`(강하게). 공식 보고는 `calm`이나 `standard`. `bold`의 `track`은 섹션이 바뀔 때 `canvas`처럼 크게 움직인다.

**넣기** — 덱을 완성하고(스타일을 쓰면 스타일까지 입힌 뒤) 실행한다. 다시 실행하면 바뀌고 `none`이면 걷어낸다.

```
python scripts/deck_motion.py apply deck.html              # 기본(track standard)
python scripts/deck_motion.py apply deck.html dolly bold    # 다른 카메라·세기
python scripts/deck_motion.py apply deck.html none
```

**자동으로 되는 것**
- 이어지는 선 하나가 표지 띠 → 목차 → 머리글 진행선(쪽이 갈수록 길어짐) → 간지 → 마무리 띠로 이어진다.
- 섹션 번호(목차 번호·간지 큰 번호 → 머리글 번호), 로고(표지 → 감사 쪽), 앞뒤 쪽에 한 번씩 나오는 같은 핵심 숫자가 이어진다.
- 제목은 낱말 단위로 올라오고, 카드는 카메라가 움직인 방향에서 차례로, 막대는 자라고, 추세선은 그려지고, 표는 줄마다 펼쳐지고, 지표 숫자는 올라간다.
- 목차·간지 목록을 누르면 그 항목이 커져 다음 쪽이 된다.

**직접 지정하는 것** (편집 모드 아래 막대에서도 고른다)

| 속성 | 하는 일 | 한도 |
|---|---|---|
| `data-key="이름"` | 앞뒤로 이어진 두 쪽에 같은 이름을 주면 그 개체가 이어져 움직인다(한 쪽에 같은 이름은 하나) | 쪽당 3개 |
| `data-zoom="1"` | 그 클릭에 카메라가 그 개체로 다가가고 나머지는 흐려진다. 다음 클릭에 다음 줌 또는 전체로. `data-step`과 같은 번호로 함께 쓸 수 있다 | 쪽당 3개, 덱에 3~4쪽 |
| `data-spot="1"` | 그 클릭에 카메라는 그대로 두고 그 개체만 밝힌다 | 쪽당 3개 |
| `data-portal` | 다음 쪽으로 갈 때 이 개체가 커져 다음 쪽이 된다 | 덱에 1~2곳 |
| 쪽의 `data-transition` | `track`·`dolly`·`orbit`·`canvas`·`none` 중 그 쪽만 다른 카메라 | 덱에 1~2쪽 |

발표 중 **Ctrl+클릭**은 누른 개체로 줌(다시 누르거나 Esc로 복귀), **O**는 전체 지도(쪽을 누르면 이동), **V**는 대본 창, **N**은 모션 켜기·끄기다. 대본이 있으면 이 속성들은 손으로 붙이지 않고 "대본과 연출"로 붙인다.

**함께 쓰지 않는 것** — `data-fx`(자동 연출)는 모션이 대신하므로 넣지 않는다. `data-anim`은 그대로 되지만 쪽당 하나로 줄인다.

**안전장치** — 운영체제의 '움직임 줄이기'가 켜졌거나 브라우저가 지원하지 않으면(Chrome·Edge 111 이상 권장) 기존 전환으로 나온다. 느린 PC에서 세 번 연속 끊기면 스스로 기본 전환으로 바꾸고 알린다. 발표 PC에서 한 번 넘겨 보라고 안내한다.

**검수** — 모션을 넣은 뒤 ① "검수"의 넘침 검사 ② 발표 화면으로 처음부터 끝까지, 뒤로도 넘겨 오류가 없는지 ③ 줌 순서가 말하는 순서와 맞는지 ④ PDF가 모션 없는 모습과 같은지 본다. 예시는 `examples/motion-demo.html`.

## 대본과 연출 (대본 → 연출 기획 → 자동 부여)

모션을 쓰는 발표자료는 **대본을 먼저 쓰고, 대본에서 연출을 뽑는다.** 효과를 먼저 고르고 말을 맞추지 않는다. 사용자가 "대본", "스크립트", "연출", "모션"을 요청하면 이 절차로 만든다(모션만 요청해도 같다). 사용자가 대본을 주면 그 문장을 고치지 않고 쓴다.

**순서**
1. **쪽마다 할 말을 먼저 쓴다.** 쪽 구성표(작업 순서 3)에서 쪽마다 `역할 · 청중이 알게 될 것 · 말 3~5문장`을 정한다. 첫 문장은 화면을 읽지 않고 이 쪽의 뜻을 말하고, 마지막 문장은 다음 쪽으로 이어 준다. 자료에 없는 사실을 말에 넣지 않는다. 분당 260자(공백 제외)로 시간을 맞춘다.
2. **말을 받쳐 주는 화면을 만든다.** 문장에서 부를 개체(카드·숫자·표·블록)가 화면에 하나씩 있게 쪽 유형을 고른다. 이름이 애매한 개체에는 `data-o="이름"`을 붙인다.
3. **대본 파일을 쓴다** — `<덱이름>-대본.md`. `python scripts/deck_direct.py objects <덱.html>`로 부를 수 있는 이름을 확인하고 문장 끝에 `[개체 | 의도]`를 붙인다. 의도를 비우면 문장의 말(첫째·특히·반면·정리하면 등)과 숫자로 판단한다.
4. **연출 계획을 본다** — `deck_direct.py plan`. 연출표에서 ① 강조가 핵심 문장에만 있는지 ② 같은 무게의 항목이 같은 효과인지 ③ "확인할 것"이 비었는지 보고 대본을 고친다.
5. **붙인다** — `deck_direct.py apply <덱.html> <대본.md>`. 쪽·개체에 효과를 붙이고 모션을 넣고 `<덱이름>-연출표.md`를 만든다. 다시 실행하면 이 도구가 붙인 것만 새로 붙인다. 편집 모드에서 사람이 고친 효과가 있는 쪽은 통째로 그대로 둔다.
6. **검수** — 넘침 검사 뒤 발표 화면에서 처음부터 끝까지, 뒤로도 넘긴다. 누른 횟수가 연출표의 클릭 합계 + (쪽수 − 1)과 같은지 본다.

```
# 자료 제목
분위기: 공식 보고          (심사 · 공식 보고 · 설명 · 교육 · 설득 · 제안 · 홍보 · 행사)
시간: 10분
카메라: track              (생략하면 track)

## 6쪽 수료 인원
올해 목표는 240명이었습니다. [목표]
지금까지 261명이 수료해 목표를 넘었습니다. [완료 · 집계 | 숫자]
특히 재직자가 161명으로 가장 많았습니다. [완료 재직자 | 강조]
정리하면 목표를 넘어섰습니다. [전체]
```

| 의도 | 이런 말 | 붙는 연출 |
|---|---|---|
| 차례 | 첫째·먼저·다음으로, 나란한 항목을 이어 말할 때 | 말할 때 하나씩 등장 |
| 강조 | 특히·핵심·무엇보다 | 카메라가 다가감(한도를 넘거나 넓은 블록이면 조명) |
| 숫자 | 화면의 숫자를 말할 때 | 등장하며 숫자가 올라감 |
| 비교 | 반면·대비·보다 | 등장하고 그것만 밝힘 |
| 흐름 | 거쳐·이어져·단계 | 순서대로 그것만 밝힘(퍼널·단계처럼 이어진 그림은 감추지 않음) |
| 전체 | 정리하면·종합하면 | 물러나 쪽 전체를 봄 |
| 전환 | 이야기의 방향이 바뀔 때(직접 적음) | 그 쪽만 다른 카메라(핵심 메시지 `dolly`, 간지 `canvas`) |
| 연결 | 앞서·방금 본(개체와 함께, 이어질 두 쪽에 모두) | 앞뒤 쪽의 개체가 이어져 움직임 |
| 들어가기 | 자세히 들어갈 때(직접 적음) | 그 개체가 커져 다음 쪽이 됨 |
| 없음 | 말만 할 때 | 효과 없음 |

**한도(분위기별, 도구가 지킨다)** — 쪽당 클릭 4~6번, 쪽당 줌 1~3번, 줌을 쓰는 쪽 25~50%, 다른 카메라 1~2쪽. 넘으면 줌은 조명으로, 클릭은 앞 클릭과 함께로 낮추고 연출표에 이유를 남긴다. 표지·목차·간지·감사 쪽은 자동 등장만 쓴다. 표의 줄은 감추지 않고 조명·줌만 쓴다.

**대본 창** — 발표 중 **V**를 누르면 발표자용 새 창에 지금 할 말·다음 쪽·지난 시간이 나오고 클릭에 맞춰 넘어간다. 새 창이 전체 화면을 풀 수 있으니 발표 시작 전에 열어 두 번째 화면에 놓으라고 안내한다.

**공개 범위** — 대본은 덱 파일 안에 들어간다. 외부 공유본이면 `--no-notes`로 붙이고, 대본·연출표 파일은 보내지 않는다. 대본을 걷어내려면 `deck_direct.py clear`.

**전달** — 덱·대본·연출표를 함께 주고, 답변에 예상 시간과 계획 시간의 차이, 강조로 정한 문장, "확인할 것"을 적는다. 예시는 `examples/motion-demo.html`과 `examples/motion-demo-script.md`.

## 차트 (Chart.js, 선택)

기본 차트는 위 쪽 유형(P 추세, Q 세로 막대, H 막대 카드, U 퍼널)으로 그린다. 인터넷 없이도 보이고 인쇄가 가장 안정적이다. 그것으로 표현하기 어려운 형태(누적·혼합·2축·도넛·레이더·산점도·일정 막대 등)이거나 사용자가 차트를 다양하게 원하면 **Chart.js 차트**를 쓴다. 차트 종류는 Chart.js 공식 예제(chartjs.org/docs/latest/samples)를 따른다.

**불러오기** — 차트가 하나라도 있으면 `<head>` 끝에 넣는다(버전·무결성 값 그대로).

```html
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.6.2/dist/chart.umd.min.js" integrity="sha384-wFIO1nJgUOP2XDesMi2Xqyej8+jLnzOfBrJbdvz7Pp+UI88xOiL08fKFupi2KqR0" crossorigin="anonymous" defer></script>
```

**넣는 법** — `figure.cjs` 안에 `canvas`와 설정 JSON을 둔다. 높이는 `style="height:…px"`로 정한다(본문 전체 차지 440px 안팎, `split` 왼쪽 320px 안팎).

```html
<figure class="cjs" style="height:440px"><canvas role="img" aria-label="분기별 상담 건수"></canvas><script type="application/json">{"type":"bar","data":{"labels":["1분기","2분기","3분기","4분기"],"datasets":[{"label":"상담 건수","data":[38,52,71,84]}]},"ptp":{"unit":"건","labels":true,"target":{"value":60,"label":"분기 목표 60건"}}}</script></figure>
```

- JSON은 Chart.js 설정 그대로(`type`·`data`·`options`)이고, 색은 쓰지 않는다. 색·글꼴·눈금·범례는 그 쪽의 CSS 변수(`--blue`·`--slate`·`--font`)에서 자동으로 맞춘다(시안의 색을 바꿔도 따라감). 여러 데이터셋은 주색 → 회청색 → 연한 주색 순.
- `ptp` 칸(이 스킬 전용): `unit` 단위 · `labels` 값 표시(`true` 전부, `"bar"` 막대·도넛만, `"line"` 선만). 값 글자는 서로·막대·선의 점과 겹치지 않는 자리를 자동으로 고른다: 막대 값은 막대 위 → 막대 안(흰 글자) → 더 위, 선 값은 점 위 → 아래 → 오른쪽 → 왼쪽, 같은 점의 같은 값은 한 번만. 누적 막대는 칸 안, 도넛은 % · `target` `{value,label}` 목표선(빨강 점선, 이름은 막대와 겹치지 않는 끝에) · `horizontal` 가로 막대 · `focus` 강조할 항목 번호(나머지는 연한 색).
- 예상·전망 데이터셋에는 `"ptp":"forecast"`를 붙인다(빨강 점선). 빨강은 예상·목표선에만 쓴다.
- 발표 중 그 쪽(또는 그 단계)이 나타날 때 차트가 다시 그려지며 나타나고, 보기 화면에서는 마우스를 올리면 값이 보인다. 편집 모드에서는 차트 상자를 옮기고 크기를 바꿀 수 있다. 데이터를 고칠 때는 JSON을 고친다.
- 인터넷 연결이 없거나 설정이 잘못되면 차트 자리에 같은 데이터의 표와 안내 한 줄이 나온다. 인터넷이 없는 곳에서 발표할 자료면 Chart.js 대신 기본 차트 유형을 쓴다.

| 보여 줄 것 | `type`·설정 | 공식 예제 |
|---|---|---|
| 항목 비교 | `bar` | Bar › Vertical |
| 긴 항목명·순위 | `bar` + `ptp.horizontal` (+ `ptp.focus`) | Bar › Horizontal |
| 구성 합계 비교 | `bar` + `options.scales.x.stacked`·`y.stacked` | Bar › Stacked |
| 집단별 누적 | `bar` + 데이터셋 `stack` 이름 | Bar › Stacked Groups |
| 기간·일정 | `bar` + 데이터 `[시작, 끝]` + `ptp.horizontal` | Bar › Floating |
| 시간 추세 | `line` (+ 예상 구간 `ptp:"forecast"`) | Line › Line |
| 제도·단가처럼 계단식 변화 | `line` + 데이터셋 `stepped:true` | Line › Stepped |
| 누적 규모 추세 | `line` + 데이터셋 `fill:true` + `y.stacked` | Area › Line Stacked |
| 단위가 다른 두 지표 | 데이터셋 `yAxisID` + `options.scales`에 두 축 | Line › Multi Axis |
| 실적과 달성률 | `bar` + 선 데이터셋 `"type":"line"` (2축) | Other › Combo Bar/Line |
| 구성비(5개 이하) | `doughnut`(`options.cutout`) · `pie` | Other › Doughnut · Pie |
| 역량·평가 항목 비교 | `radar`(5~8축, `scales.r.min`·`max`) | Other › Radar |
| 두 수치의 관계 | `scatter`(데이터 `{x,y}`) | Other › Scatter |
| 세 수치의 관계 | `bubble`(데이터 `{x,y,r}`) | Other › Bubble |

- 혼합 차트(막대 + 선)는 값 글자가 많아 복잡해지기 쉽다. 결론에 필요한 쪽만 값을 보이거나(`"labels":"bar"`), 선 값을 축으로만 읽게 한다. 완성 후 화면 이미지에서 글자가 겹치지 않는지 눈으로 확인한다.
- 쓰지 않는 것: 극좌표(polar area, 읽기 어려움), 3D·그라데이션 채우기, 5조각 넘는 파이·도넛, 데이터셋 5개 넘는 차트. 막대 차트의 값축은 0부터 시작한다(Chart.js 기본).
- 차트 쪽에도 결론 문장(h2), 기준일·단위(`note`)를 둔다. 수치는 자료의 값만 쓴다.
- 차트(Chart.js·ECharts)가 든 덱은 검수 스크립트가 인터넷에서 차트 도구를 받은 뒤 찍도록 `wait_until='networkidle'`로 연다(아래 "검수"에 반영됨).

## 차트 (ECharts, 선택)

Chart.js에 없는 형태 — **흐름(생키)·구성 비중(트리맵·선버스트)·달성률 게이지·요일×시간 같은 표(히트맵)·기관 관계도** — 가 결론을 가장 잘 보여 줄 때만 Apache ECharts를 쓴다. 막대·선·도넛·레이더처럼 Chart.js로 되는 것은 Chart.js로 그린다(한 덱에 두 도구를 섞어도 되지만, 같은 종류의 차트는 한 도구로 통일). 차트 종류는 ECharts 공식 예제(echarts.apache.org/examples)를 따른다.

**불러오기** — ECharts 차트가 하나라도 있으면 `<head>` 끝에 넣는다(버전·무결성 값 그대로, 약 1.1MB).

```html
<script src="https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js" integrity="sha384-C2iskrW/uPW46KzOjrvJIQo4YkV8lkD+QS0CrDN18IIPIpT/g2USu8bTP3nvmIAD" crossorigin="anonymous" defer></script>
```

**넣는 법** — `figure.ec` 안에 설정 JSON 하나를 둔다. 높이는 `style="height:…px"`, 화면 읽기 도구용 이름은 `data-label`.

```html
<figure class="ec" style="height:420px" data-label="2026년 사업비 집행 흐름"><script type="application/json">{"series":[{"type":"sankey","data":[{"name":"국비"},{"name":"도비"},{"name":"기업지원"},{"name":"인력양성"},{"name":"운영"}],"links":[{"source":"국비","target":"기업지원","value":32},{"source":"국비","target":"인력양성","value":12},{"source":"도비","target":"기업지원","value":8},{"source":"도비","target":"운영","value":6}]}],"tooltip":{},"ptp":{"unit":"억원","labels":true}}</script></figure>
```

- JSON은 ECharts `option` 그대로이고 색·글꼴은 쓰지 않는다. 색(주색 → 회청색 → 연한 주색, 연한 칸은 진한 글자), 글꼴, 축·눈금·범례, 생키(출발 마디 주색·도착 마디 회청색·흐름선), 게이지 모양은 그 쪽의 CSS 변수에서 자동으로 맞춘다. 인쇄가 선명하도록 SVG로 그린다.
- `ptp` 칸(이 스킬 전용): `unit` 단위(값 표시·마우스 올림·게이지 숫자에 붙음) · `labels: true` 값 표시(파이는 이름과 %, 생키·트리맵·선버스트·깔때기는 이름과 값). 빨강은 쓰지 않는다(예상·목표선은 Chart.js 차트에서).
- 발표 중 그 쪽(또는 그 단계)이 나타날 때 다시 그려지며 나타나고, 숨어 있던 쪽은 처음 보일 때 그린다. 편집 모드에서 상자를 옮기고 크기를 바꾸면 차트가 따라 맞춰진다. 데이터는 JSON을 고친다.
- 인터넷 연결이 없거나 설정이 잘못되면 같은 데이터의 표(범주축 차트는 항목별, 히트맵은 가로×세로 칸, 생키·관계도는 출발·도착·값, 그 밖에는 이름·값)와 안내 한 줄이 나온다. 인터넷이 없는 곳에서 발표할 자료면 쓰지 않는다.

| 보여 줄 것 | `series.type`·설정 | 공식 예제 |
|---|---|---|
| 예산·인원이 어디서 어디로 가는지 | `sankey` (`data` 이름 목록 + `links` 출발·도착·값) | Sankey › Basic Sankey |
| 큰 묶음 안의 비중(항목 6개 이상) | `treemap` (`data`의 `name`·`value`, 하위는 `children`) | Treemap › Basic |
| 2단계 구성비(분야 → 세부) | `sunburst` (`children`, 두 단계까지) | Sunburst › Basic |
| 목표 달성률 하나 | `gauge` (`data:[{"value":87,"name":"달성률"}]`, `max`, `ptp.unit:"%"`) | Gauge › Progress Gauge |
| 단계별 감소(신청 → 선정 → 완료) | `funnel` (`sort:"none"`이면 입력 순서) | Funnel › Basic |
| 두 범주의 교차 크기(지역×분야, 월×과정) | `heatmap` + `xAxis`·`yAxis` 범주 + `visualMap` | Heatmap › Cartesian |
| 기관·기업 사이 관계 | `graph` (`layout:"circular"` 또는 `"force"`, 노드 15개 이하, 이름은 원 아래) | Graph › Les Miserables(단순화) |

- 게이지는 한 쪽에 하나 또는 나란히 두세 개(같은 크기)까지 쓴다. 바늘·눈금은 기본으로 숨겨져 숫자와 진행 막대만 보인다.
- 지도는 ECharts에 들어 있지 않아 지역 경계 파일(GeoJSON)이 따로 필요하다. 사용자가 지도 파일을 주면 그때만 `echarts.registerMap`으로 덱 단위 스크립트에 넣고, 인터넷에서 지도 파일을 찾아 넣지 않는다.
- 쓰지 않는 것: 3D·극좌표 막대·테마 강, 애니메이션 효과(물결·반짝임), 노드 15개 넘는 관계도, 세 단계 넘는 선버스트. 차트 쪽에도 결론 문장(h2), 기준일·단위(`note`)를 둔다.

## QR 코드 (선택)

신청서·설문·자료 받기·행사 안내처럼 **발표를 본 사람이 휴대폰으로 바로 열어야 하는 주소**가 있을 때 마무리 쪽이나 감사 쪽에 QR 코드를 넣는다. 주소는 사용자가 준 것만 쓴다(만들거나 줄임 주소로 바꾸지 않는다).

```html
<div class="qr-panel"><figure class="qr" data-qr="https://example.or.kr/apply"></figure><div><b>참가 신청</b><span>11. 20.(목)까지 휴대폰으로 신청</span><small>example.or.kr/apply</small></div></div>
```

- `figure.qr`의 `data-qr`에 주소(또는 짧은 글)를 넣으면 SVG로 그린다. 크기는 `style="width:…px"`(기본 150px, `qr-panel` 안 128px). 인쇄본에서도 2cm보다 작게 하지 않는다.
- `qr-panel`은 QR 왼쪽 + 이름(`b`)·설명(`span`)·주소 글자(`small`)다. 주소 글자를 꼭 함께 써서 QR을 못 읽는 사람도 입력할 수 있게 한다. 감사 쪽에서는 `thanks-main`의 발표자 줄 아래에 둔다. 한 쪽에 QR은 둘까지.
- 도구(qrcode-generator, MIT)는 `assets/vendor/qrcode.js`에 있고 "파일 구성"의 넣기 코드가 QR이 있는 덱에만 파일 안에 넣는다. 그래서 인터넷 없이도 그려진다. 코드 실행이 안 되는 환경에서는 대신 `<head>` 끝에 `<script src="https://cdn.jsdelivr.net/npm/qrcode-generator@2.0.4/dist/qrcode.js" integrity="sha384-e9EFD6BGC90bkW9aDV5xbbBfzwN7G8YImHao2lfLVKV/hPB0E0go+H3I64h7oHtA" crossorigin="anonymous" defer></script>`를 넣는다.
- 도구를 불러오지 못하면 QR 자리에 주소 글자가 나온다. 편집 모드에서 ‘저장’한 파일에는 그려진 QR이 그대로 남는다.
- 완성 후 화면 이미지의 QR을 휴대폰으로 찍어 주소가 맞게 열리는지 확인한다(검수 체크리스트).

## 로고 (CI)

스킬 폴더의 `assets/`에 재단 CI(활용 가이드라인 2022. 05. 27. 교정판)의 로고를 배경이 투명한 PNG로 담았다.

| 파일 | 형태 | 쓰는 곳 |
|---|---|---|
| `logo-ko-h.png` | 가로형 한글 약식 ((재)포항테크노파크) | 기본. 표지 A1·A2와 감사 쪽의 오른쪽 아래 |
| `logo-koen-h.png` | 가로형 한영 약식 (영문 병기) | 대외·외부 공유본 표지 |
| `logo-en-h.png` | 가로형 영문 약식 | 영문 자료 |
| `logo-koen-v.png` | 세로형 한영 공식 | 감사 쪽 가운데 배치 등 세로 공간 |
| `logo-symbol.png` | 심볼(TP)만 | 기관명 글자가 바로 옆에 있는 좁은 자리에만 |
| `…-white.png` | 위 다섯 가지의 흰색 단색판 | 진한 배경(파란 면·사진 위). 띠형 표지 A3는 `logo-koen-v-white.png` |

파일 하나로 배포되도록 data URI로 내장한다. `SKILL_DIR`은 이 SKILL.md가 있는 폴더다.

```python
import base64,pathlib
SKILL_DIR=pathlib.Path('…/ptp-deck')        # 이 스킬 폴더
def logo(name): return 'data:image/png;base64,'+base64.b64encode((SKILL_DIR/'assets'/f'{name}.png').read_bytes()).decode()
# <img class="logo" src="{logo('logo-ko-h')}" alt="(재)포항테크노파크">
```

- **넣는 자리(두 곳만)**: 표지와 감사 쪽에 한 번씩, 같은 자리·같은 크기로 둔다. 표지 A1·A2는 `cover-bottom` 오른쪽(발표자 정보 맞은편, 서명 자리), 감사 쪽은 `thanks-bottom` 오른쪽. 띠형 표지 A3만 파란 면 맨 위에 흰색 로고(`<img class="logo cs-logo" src="…logo-koen-v-white…">`)를 둔다. 표지 위쪽에는 로고 대신 자료 종류와 일자를 쓰고, 목차·간지·내용 쪽에는 넣지 않는다(바닥글의 기관명 글자로 충분).
- **CI 지키기**: 가로·세로 비율을 유지한다(편집 모드에서 크기를 바꿔도 비율이 고정된다). 늘이기·회전·색 바꾸기·외곽선·그림자·일부 자르기를 하지 않는다. 밝은 바탕에는 원색 로고를, 진한 바탕(파란 면·어두운 사진)에는 로고 전체를 흰색으로 바꾼 `-white` 파일을 쓴다(원색 로고를 진한 바탕에 그대로 놓지 않는다). 흰 판(`cs-plate`) 위에 원색 로고를 놓아도 된다. 주변에 심볼 높이의 1/4 이상 여백을 둔다. 가로형은 높이 7mm, 심볼은 6mm보다 작게 쓰지 않는다.
- **로고를 쓰지 않는 경우**: 기관명을 다른 기관으로 바꾼 자료, 공동 주최에서 주관 기관 로고 규정이 따로 있는 자료. 다른 기관 로고는 사용자가 준 파일만 쓴다.
- **파일이 없을 때**: `assets/`가 없으면(SKILL.md만 설치된 경우) 사용자가 로고 파일을 주면 그것을 쓰고, 없으면 기관명 글자로 둔다.
- **CI 색상**: 파랑 `#0D4D96`(C100 M80 Y10), 주황 `#F5821E`(M60 Y100), 회색 `#656868`, 검정 `#181312`. 덱의 주색 `--blue`(#005BAC)는 화면 가독성 기준의 파랑으로 CI 파랑과 약간 다르다. CI 색으로 맞추려면 `:root`에서 `--blue:#0D4D96`으로 바꾸고, 주황은 장식(감사 쪽 띠 `thanks-rule` 등)에만 쓴다(상태 표현의 빨강을 주황으로 바꾸지 않는다).

## 글꼴

글꼴은 무료 웹폰트를 쓴다. `:root`의 `--font`(본문)·`--font-head`(제목)로 정하고, 값은 "디자인 보기"의 글꼴 조합만 쓴다. 기본은 프리텐다드다. 인터넷이 없으면 맑은 고딕(Mac은 Apple SD Gothic Neo)으로 대체된다.

- **기본(필수):** `<head>`의 `<title>` 바로 뒤에 프리텐다드 링크를 넣는다(필요한 글자만 내려받는 방식이라 가볍다).
  ```html
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
  ```
- **Google 글꼴(본고딕·명조·IBM Plex를 쓸 때):** 그 조합의 `family=`만 넣는다.
  ```html
  <link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@700;900&display=swap">
  ```
- **SUIT·G마켓 산스·페이퍼로지:** CSS의 `@font-face`에 이미 들어 있다. 따로 넣을 것이 없다.
- **인터넷 없는 곳에서 발표할 자료:** 사용자가 서체 파일(.woff2/.ttf)을 주면 base64로 내장한다(`@font-face{font-family:Paperlogy;src:url(data:font/woff2;base64,…) format("woff2");font-weight:400}`, 굵기마다 하나). 파일을 어디서 구할지 찾아다니지 않는다. 서체 3개면 약 1~4MB가 늘어난다. 파일이 없으면 웹폰트로 만들고 "인터넷이 없으면 맑은 고딕으로 보인다"고 알린다.
- 검수는 최종 글꼴이 내려받아진 상태로 한다(검수 스크립트가 `networkidle`까지 기다린다). 글꼴에 따라 줄바꿈과 쪽 높이가 달라진다.

## 이미지 내장

사용자가 준 사진·배경 이미지만 쓴다. 파일 하나로 배포되도록 `data:` URI로 내장한다(큰 이미지는 장변 1600px, JPEG 품질 85 정도로 줄인다).

```python
import base64
b64=base64.b64encode(open('photo.jpg','rb').read()).decode()
src='data:image/jpeg;base64,'+b64   # <img src="..."> 또는 style="--art:url(...)"
```

배경 그림은 `<section class="sheet has-art" style="--art:url(data:image/png;base64,…)">`. 흰 바탕, 오른쪽 가운데~위쪽에만 그림이 있는 이미지가 맞다(오른쪽 아래는 표지 로고 자리). 글자가 올라가는 카드는 이미 반투명 흰 면이다.

### 배경 그림 가져오기·만들기 (선택)

표지(A1·A2)와 감사 쪽의 `has-art` 배경 그림을 실행 환경에 있는 도구로 가져오거나 만든다. 내용 쪽에는 넣지 않는다(글·표 가독성). 사용자가 배경 그림을 원하거나, ① 디자인 보기 질문 때 "표지 배경 그림을 넣을까요? (캔바 디자인 이름이 있으면 알려 주세요)"를 한 줄 덧붙여 물어 "넣는다"는 답을 받았을 때만 쓴다. 답이 없거나 무인 실행이면 넣지 않는다(밋밋하면 "표지 장면").

**도구 고르기** — 사용자가 도구를 지정하면 그것을, 아니면 위에서부터 쓸 수 있는 첫 도구를 쓴다.

| 순서 | 도구 | 있는지 확인 | 하는 일 |
|---|---|---|---|
| 1 | 사용자가 준 이미지 | 첨부·경로 | 그대로 쓴다 |
| 2 | 모델 자체 이미지 생성 | 지금 쓰는 모델·앱에 이미지 생성 기능(이미지 생성 도구)이 있으면 | 아래 프롬프트로 생성 |
| 3 | Gemini CLI 또는 ChatGPT(Codex) CLI | `gemini --version`이 되고 이미지 생성 확장(예: nanobanana)이 설치돼 있거나, `codex --version`이 되면 | `gemini -p "<프롬프트> … 작업폴더/bg.png로 저장"`처럼 비대화형으로 생성. Codex: `codex --version`이 되면 작업 폴더에서 `codex exec --skip-git-repo-check --sandbox workspace-write "이미지 생성 기능으로 <프롬프트>, bg.png로 저장. 생성 기능이 없으면 만들지 말고 '이미지 생성 불가'라고만 답해"` |
| 4 | 캔바 연결(`canva` 이름이 붙은 도구) | 도구 목록 | 사용자가 말한 디자인 검색 → 첫 쪽 PNG 내보내기. 디자인이 없고 사용자가 원하면 캔바 AI 이미지 생성 |
| 5 | Claude(이미지 생성 도구 없음) | 항상 | 프로그래밍 언어(Python·JS 등)로 필요한 그림을 SVG로 직접 그린다(선·도형으로 주제의 상징 하나). 이것도 어울리지 않으면 "표지 장면"을 쓴다 |

- **캔바 AI 생성의 한계:** 캔바 연결로 만든 그림은 작은 미리보기(약 200px)만 바로 받을 수 있다. 원본을 받으려고 그림을 새 디자인에 넣어 내보내면 캔바가 그림을 다시 그려(예: 쪽 전체를 덮는 무늬) 원래 그림과 달라질 수 있다. 그래서 캔바 AI 그림은 사용자가 캔바에서 그 그림을 직접 내려받아 파일로 넘겨주게 하거나, 받은 그림을 원래 그림과 비교해 다르면(배치·여백 규칙 위반 포함) 쓰지 않고 다음 순서(5, SVG)로 넘어간다. 미리보기 크기 그림은 표지 배경에 쓰지 않는다(흐리게 보인다).
- 확인 명령이 실패하거나 도구가 없으면 조용히 다음 순서로 넘어가고, 최종 답변에 어떤 도구로 만들었는지 적는다. 도구 설치·로그인·API 키 입력은 하지 않는다(필요하면 사용자에게 안내만).

**생성 프롬프트(2·3·캔바 AI 공통)** — "{주제의 상징 하나}, 흰 바탕, 오른쪽 가운데~위쪽 1/3에만 그림, 왼쪽과 오른쪽 아래 모서리(로고·발표자 자리)는 비움, 글자·숫자·로고 없음, {덱 주색 이름}과 연한 같은 계열 색, 평면 일러스트, {가로:세로 비율}". 실존 기관 로고·인물·상표·특정 작가 화풍을 넣지 않는다. 사진처럼 보이는 가짜 현장 사진은 만들지 않는다(현장 사진은 사용자가 준 것만).

**받아서 넣기**
1. 크기는 자료 비율에 맞춘다(A4 가로 약 1754×1240px, 16:9 1920×1080px, 4:3 1600×1200px). 비율이 다르면 `center/cover`로 잘린다고 알린다.
2. 캔바처럼 외부에서 **파일을 내려받을 때는 미리** 파일명·출처(디자인 제목)·대략 크기를 알리고 동의를 받는다.
3. 파일을 작업 폴더에 두고 "사진·그림"의 base64 방법으로 `--art:url(data:image/png;base64,…)`에 넣는다. 2MB를 넘으면 JPG 품질 80으로 줄인다(단일 HTML 용량). SVG면 `data:image/svg+xml;base64,…`.
4. 생성한 그림은 넣기 전에 사용자에게 보여 준다(시안 파일 표지에 넣어 함께 보여 줘도 된다).

**확인** — 넣은 뒤 표지 글자와 대비, 그리고 그림이 로고·발표자 정보와 겹치지 않는지 화면 이미지로 본다. 겹치면 그림 위치를 바꿔 다시 만든다. 대비가 낮으면 투명도를 낮추지 말고 다시 만들거나 빼자고 제안한다. 배경 그림을 쓰면 "표지 장면"(`data-scene`)과 배경 효과는 끈다(배경은 한 종류). 최종 답변의 "기본값으로 정한 항목"에 그림의 출처(사용자 제공·캔바 디자인 제목·생성 도구 이름)를 적는다.

## 편집 모드와 발표

완성된 HTML 한 파일로 바로 발표하고, 그 자리에서 고칠 수 있다. 아래 CSS·JS·툴바를 그대로 넣으면 쪽 내용에 별도 작업은 필요 없다.

- **보기 화면(발표 전)**: 쪽 하나가 화면 높이에 맞게 축소되어 툴바 아래에 한 장씩 온전히 보이고, 휠·키보드로 넘기면 쪽 단위로 딱 맞춰 이동한다(스크롤 스냅). 편집 모드에서는 자유 스크롤이다.
- **상단 툴바**: 한 줄로 묶어 왼쪽부터 쪽 이동(‹ 쪽 번호 › · 목차), 도구(포인터·펜), 작업(편집·인쇄·PDF·단축키 ?), 맨 오른쪽 파란 ‘발표 시작’ 버튼(발표 중에는 빨간 ‘발표 종료’). 쪽 번호를 누르면 목차가 열리고, 버튼마다 마우스를 올리면 단축키가 보인다. 발표 중에는 편집·인쇄가 숨고 포인터가 나타나며, 편집 중에는 도구가 숨는다.
- **목차 창**(`G`, 툴바의 쪽 번호·목차): 섹션(번호 배지·이름·쪽 범위) 아래에 그 섹션의 쪽이 들여 쓰여 있고, 표지·목차·마무리는 이름표가 붙은 한 줄이다. 지금 쪽과 그 섹션이 파랗게 강조되고 위쪽에 `7 / 9쪽`처럼 위치가 보인다. 긴 제목은 한 줄로 줄여 "…"로 끝내고 마우스를 올리면 전체 제목이 보인다. ↑↓로 고르고 Enter로 이동, 섹션 이름을 누르면 그 섹션 첫 쪽으로 간다.
- **발표 보기**(`F` 또는 ‘발표 시작’): 브라우저 전체 화면으로 전환하고, 쪽을 화면에 맞는 최대 크기로 확대해 한 쪽씩 보여 준다(검은 배경). 창·전체 화면·앱 미리보기 창 크기가 바뀌면 자동으로 다시 맞춘다(크기 변경 신호가 오지 않는 환경을 위해 0.4초마다 화면 크기도 직접 비교한다). 배율은 숨은 측정 상자로 재므로 어느 쪽에서 발표를 시작하거나 전체 화면을 켜고 꺼도 화면에 꽉 차게 맞는다. 쪽 비율을 유지하므로 A4 가로를 16:9 화면에 띄우면 좌우에 검은 여백이 남는다(여백 없이 꽉 채우려면 크기를 16:9로 만든다). 상단 막대는 숨겨져 있다가 마우스를 화면 맨 위로 올리거나 `M`을 누를 때만 나타나고, 빨간 ‘발표 종료’ 버튼이 종료 버튼이다. 시작할 때 아래쪽에 짧은 안내 띠가 뜨고, `?`로 전체 단축키 창을 연다. 주소 끝 `#p3`으로 특정 쪽을 바로 연다. 전체 화면이 거부되거나 0.9초 안에 응답이 없으면(앱 미리보기 창·메일·메신저 미리보기처럼 다른 화면 안에 끼워 연 경우, iPhone 등) 창 안에서 최대 크기로 보이고 위쪽에 안내가 뜬다. 끼워 연 화면이면 ‘새 창에서 열기’ 버튼(새 창이 막히면 파일을 내려받게 함), 일반 브라우저면 F11(맥 Ctrl+Cmd+F) 안내다. 새 창은 주소 끝 `#p3-present`로 그 쪽부터 발표 상태로 열리고, 한 번 클릭하면 전체 화면이 된다. 보기 화면에서 여러 쪽이 한 화면에 보여도 ‘발표 시작’은 맨 위 쪽부터 시작한다.
- **화면 전환 효과**: 발표 중 쪽이 바뀔 때 0.3초 동안 서서히 나타난다(기본 `fade`). `<div id="deck" data-transition="fade">`의 값을 `slide`(진행 방향으로 살짝 밀며 나타남, 여러 쪽을 건너뛰면 서서히)·`zoom`(살짝 확대되며)·`up`(아래에서 올라오며)·`wipe`(왼쪽부터 닦아내듯)·`none`(효과 없음)으로 바꿀 수 있고, 쪽마다 `section.sheet`에 `data-transition`을 주면 그 쪽만 다르게 넘어간다(편집 모드의 '전환'으로도 지정). 사용자가 원하면 그 값으로 만든다. 운영체제의 '움직임 줄이기' 설정이 켜져 있으면 효과 없이 바로 바뀐다. 보기 화면·편집·인쇄에는 적용되지 않는다.
- **쪽 넘김 규칙**: 키보드는 언제나 같다. ←/→·PageUp/Down, 발표 중 Space·↑·↓, 숫자+Enter(쪽 번호), Home/End, `[`·`]`(섹션), `G`(목차 창에서 쪽·섹션 선택). 마우스는 켜 둔 도구에 따라 다르다. 도구 없음이면 클릭(왼쪽 1/3 이전, 나머지 다음, 한 번에 한 쪽)·휠(마우스 휠 한 칸에 한 쪽, 터치패드는 한 번 쓸기에 한 쪽)·드래그(왼쪽·위로 다음, 오른쪽·아래로 이전, 60px 이상)로 넘기고, 레이저 포인터는 더블클릭으로만 넘기고(왼쪽 1/3 이전, 나머지 다음) 누른 채 움직이면 붉은 궤적이 잠깐 남았다 사라지며, 펜은 마우스가 필기 전용이라 넘기지 않는다(키보드 또는 펜 막대의 ◀ ▶).
- **도구는 한 번에 하나**: `L` 레이저 포인터(발표 중), `P` 펜(보기·발표). 다른 도구를 켜면 앞의 도구는 꺼진다. 펜을 켜면 화면 아래에 슬림한 펜 막대(색 빨강 R·파랑 U·형광 Y | 획 취소 Z·우클릭, 이 쪽 지움 X, 전체 지움 Shift+X | ◀ 쪽 ▶ | 펜 끄기(필기 유지, Esc) · 지우고 끄기(모든 쪽 필기 삭제 후 끄기, Shift+P))가 뜬다. 막대는 자동으로 숨는다(켤 때·펜 단축키를 쓸 때·마우스를 화면 아래쪽에 가져갈 때 나타나고, 그리는 동안과 2초 뒤에는 숨음). 단축키는 각 버튼에 마우스를 올리면 보인다. 필기는 쪽별로 남고 인쇄·PDF에는 나오지 않는다. 편집 모드에서는 도구가 꺼진다.
- **발표용 리모컨·화면 끄기**: 리모컨의 이전·다음(PageUp/Down), 발표 시작(F5 → 새로고침 대신 발표 시작), 화면 끄기(B·`.` 검은 화면, W·`,` 흰 화면, 아무 키나 클릭으로 복귀)를 그대로 쓴다. 이 때문에 펜 파랑은 `U`다.
- **클릭 넘김 설정**: 가리키다 무심코 클릭해 넘어가는 것을 막으려면 발표 중 상단 ‘클릭 넘김’ 또는 `K`로 끈다(키보드·리모컨·휠·드래그는 그대로). 설정은 그 브라우저에 기억된다.
- **저장 안 한 편집 경고**: 편집 후 저장하지 않았으면 편집 바의 ‘저장’ 버튼에 노란 점이 붙고, 창을 닫거나 새로고침하면 브라우저가 경고한다.
- **Esc는 한 단계씩**: 검은·흰 화면 복귀 → 열린 창(도움말·목차) 닫기 → 쪽 번호 입력 취소 → 도구 끄기 → 발표 종료. 전체 화면에서 브라우저가 Esc를 먼저 가로채지 않도록 Esc 키를 잠그고(Chrome·Edge, 이때 브라우저 안내는 ‘Esc를 길게 누르면 전체 화면 종료’로 바뀐다), 잠금이 안 되는 브라우저에서 도구를 켠 채 Esc로 전체 화면이 풀리면 발표는 유지한 채 도구만 끄고 다음 클릭에서 전체 화면으로 돌아간다.
- **편집 모드**: 툴바의 ‘편집’를 켠다. 글을 클릭하면 선택(파란 테두리), 드래그하면 이동, 더블클릭(또는 Enter)하면 글 수정, Esc로 수정 종료·선택 해제·편집 종료 순으로 빠진다.
- **크기 조절**: 모서리 점을 끌면 글 상자 폭이 바뀌면서 글자 크기가 비례해 바뀐다(안쪽 글자 포함). 좌우 점은 폭만 바꿔 줄바꿈이 달라진다. `A−`·`A＋`는 선택한 글자를 10%씩 줄이고 키운다. 사진(`img`)도 같은 방식으로 이동·크기 조절된다.
- **방향키**는 선택한 글을 1px(Shift는 10px) 옮기고, `텍스트 추가`로 새 글 상자를 만든다. Ctrl+Z 또는 `되돌리기`로 이동·크기를 되돌린다(글자 입력은 브라우저 기본 되돌리기).
- **편집 도구**는 화면 아래에 뜨는 별도 편집 바에 모인다(편집 모드에서만 보이고 인쇄에는 나오지 않는다): 텍스트 추가, 굵게·기울임·밑줄, 글자색, 좌·중·우 정렬, A−/A＋, 상위 선택, 복제, 삭제, 되돌리기, 편집본 저장. 서식은 글 입력 중 일부를 드래그해 선택하면 그 부분에만, 아니면 선택한 글 상자 전체에 적용된다.
- **개체 복사·삭제**: 글·사진·카드 모두 선택해 다룬다. `상위 선택`을 누르면 글 → 카드 → 카드 묶음 순으로 한 단계씩 큰 개체가 선택된다. `복제`(Ctrl+D)는 원본 바로 뒤에 사본을 넣고, Ctrl+C 후 Ctrl+V는 현재 쪽에 붙여 넣는다(다른 쪽에도 가능). 사본은 16px 어긋난 위치에 생기는데 카드처럼 격자·플렉스 안의 개체는 배치가 재정렬되고, 필요하면 드래그로 옥긴다. Delete는 선택한 개체를 지우고, Ctrl+Z로 복원한다(복제·붙여넣기·삭제도 되돌릴 수 있다).
- **편집본 저장**(Ctrl+S): 편집 표시를 지운 깨끗한 HTML을 `제목-편집본.html`로 내려받는다. 인쇄·PDF에는 편집 표시가 나오지 않는다.
- 편집은 화면에서만 바뀌고 원본 파일은 그대로다. 저장하지 않고 닫으면 수정이 사라진다는 점을 사용자에게 알린다.

- **진행 막대와 현재 위치**: 화면 맨 아래 얇은 막대가 섹션마다 칸으로 나뉘어 지금 어느 섹션의 몇 번째 쪽인지 보여 준다(지금 섹션 칸은 포인트 색). 칸을 누르면 그 섹션 첫 쪽으로 간다. 툴바 왼쪽에는 "자료 제목 › 섹션 › 쪽 제목"이 나온다(넓은 화면에서만). 섹션은 머리글의 섹션 번호·간지로 자동으로 나뉘므로 따로 적을 것이 없다. 인쇄에는 나오지 않는다.
- **쪽 번호로 이동**: 숫자를 치고 Enter를 누르면 그 쪽으로 간다(발표 중에도). Esc로 취소.

## 파일 구성

**CSS·JS는 옮겨 적지 않고 파일에서 넣는다.** 아래 "CSS"·"JS" 블록과 같은 내용이 스킬 폴더의 `assets/deck.css`·`assets/deck.js`에 있다. 둘을 합치면 9만 자가 넘어 손으로 옮기면 빠뜨리거나 예전 내용이 섞이기 쉽고, 그러면 발표 시작·도구가 동작하지 않는다. 코드 실행이 되는 환경에서는 쪽 마크업만 쓰고 자리표시(`/*DECK_CSS*/`·`/*DECK_JS*/`)를 파일 내용으로 바꾼다.

```python
import pathlib
SKILL_DIR=pathlib.Path('…/ptp-deck')                      # 이 스킬 폴더
html=pathlib.Path('deck.html').read_text(encoding='utf-8')
css=(SKILL_DIR/'assets'/'deck.css').read_text(encoding='utf-8'); js=(SKILL_DIR/'assets'/'deck.js').read_text(encoding='utf-8')
assert '/*DECK_CSS*/' in html and '/*DECK_JS*/' in html
html=html.replace('/*DECK_CSS*/',css,1).replace('/*DECK_JS*/',js,1)
if 'class="qr"' in html:                                   # QR 코드가 있으면 도구를 파일 안에 넣는다(인터넷 없이 그려짐)
    qr=(SKILL_DIR/'assets'/'vendor'/'qrcode.js').read_text(encoding='utf-8')
    html=html.replace('</head>','<script>'+qr+'</script>\n</head>',1)
pathlib.Path('deck.html').write_text(html,encoding='utf-8')
```

코드 실행이 안 되는 환경(대화창만 있는 앱)에서만 아래 블록을 한 글자도 빼지 않고 그대로 옮긴다. 이때는 답변에 "도구가 동작하지 않으면 다시 만들어 달라"고 한 줄 덧붙인다.

`<head>`에 `meta charset="utf-8"`, `meta viewport`, `<title>`(자료 제목), 글꼴(위 "글꼴"), `<style>/*DECK_CSS*/</style>`(덱 단위로 더하는 CSS가 있으면 그 뒤에)를 넣고 `<body>`는 다음 순서로 쓴다. 맨 앞의 `nojs` 안내는 스크립트가 돌면 숨는다(앱 미리보기처럼 스크립트가 꺼진 화면에서만 보인다).

```html
<div class="nojs" id="nojs" role="note">이 화면에서는 발표·편집 버튼이 동작하지 않습니다(스크립트가 꺼진 미리보기). 파일을 Chrome·Edge 같은 브라우저로 열어 주세요 — 파일을 더블클릭하거나 브라우저 창에 끌어다 놓으면 됩니다.</div>
<nav class="toolbar" aria-label="자료 탐색"><div class="grp"><button id="prev" class="ic" title="이전 쪽 (←)" aria-label="이전 쪽"><svg viewBox="0 0 16 16"><path d="M10 3.5L5.5 8l4.5 4.5"/></svg></button><button id="count" class="counter" title="목차 열기 (G)">1 / N</button><button id="next" class="ic" title="다음 쪽 (→)" aria-label="다음 쪽"><svg viewBox="0 0 16 16"><path d="M6 3.5L10.5 8 6 12.5"/></svg></button><button id="toc" title="목차 · 쪽 이동 (G)"><svg viewBox="0 0 16 16"><path d="M5.5 4h8M5.5 8h8M5.5 12h8M2.5 4h.01M2.5 8h.01M2.5 12h.01"/></svg><span>목차</span></button></div><i class="sep sep-t"></i><div class="grp tools"><button id="lz" class="laser" title="레이저 포인터 (L)"><svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="2.2"/><circle cx="8" cy="8" r="5.5"/></svg><span>포인터</span></button><button id="ck" class="laser on" title="클릭으로 쪽 넘기기 켜기·끄기 (K)"><svg viewBox="0 0 16 16"><rect x="4.5" y="2" width="7" height="12" rx="3.5"/><path d="M8 2v4"/></svg><span>클릭 넘김</span></button><button id="pn" class="pen-btn" title="펜 (P)"><svg viewBox="0 0 16 16"><path d="M10.5 2.8l2.7 2.7-7.7 7.7H2.8v-2.7zM9 4.3l2.7 2.7"/></svg><span>펜</span></button></div><i class="sep"></i><div class="grp"><button id="edit" title="편집 모드 (E)"><svg viewBox="0 0 16 16"><path d="M2.5 13.5h11M4 10.5l7-7 2 2-7 7H4z"/></svg><span>편집</span></button><button id="print" class="print" title="인쇄 · PDF 저장 (Ctrl+P)"><svg viewBox="0 0 16 16"><path d="M4.5 6V2.5h7V6M4.5 11.5h-2v-5h11v5h-2M4.5 9.5h7v4h-7z"/></svg><span>인쇄·PDF</span></button><button id="kh" class="ic" title="단축키 도움말 (?)">?</button></div><button id="mode" class="primary" title="발표 시작 (F)"><svg class="i-play" viewBox="0 0 16 16"><path d="M5 3.2l7.5 4.8L5 12.8z"/></svg><svg class="i-stop" viewBox="0 0 16 16"><path d="M4 4l8 8M12 4l-8 8"/></svg><span>발표 시작</span></button></nav>
<div id="deck" data-transition="fade">…쪽(sheet-wrap)들…</div>
<nav class="edit-bar" id="editbar" aria-label="편집 도구"><button id="addtext" class="txt" title="텍스트 상자 추가"><svg viewBox="0 0 16 16"><path d="M8 3v10M3.5 6V4h9v2M8 13H6M8 13h2"/></svg>텍스트</button><i class="sep"></i><div class="grp"><button id="bold" title="굵게"><b>B</b></button><button id="ital" title="기울임"><i>I</i></button><button id="und" title="밑줄"><u>U</u></button><input type="color" id="color" value="#005BAC" title="글자색" aria-label="글자색"></div><i class="sep"></i><div class="grp"><button id="aL" title="왼쪽 정렬"><svg viewBox="0 0 16 16"><path d="M2 3h12M2 6.5h8M2 10h12M2 13.5h8"/></svg></button><button id="aC" title="가운데 정렬"><svg viewBox="0 0 16 16"><path d="M2 3h12M4 6.5h8M2 10h12M4 13.5h8"/></svg></button><button id="aR" title="오른쪽 정렬"><svg viewBox="0 0 16 16"><path d="M2 3h12M6 6.5h8M2 10h12M6 13.5h8"/></svg></button></div><i class="sep"></i><div class="grp"><button id="fdown" title="글자 작게">A−</button><button id="fup" title="글자 크게">A＋</button></div><i class="sep"></i><div class="grp"><button id="up" title="상위 개체 선택"><svg viewBox="0 0 16 16"><path d="M8 13V3M4 7l4-4 4 4"/></svg></button><button id="dup" title="복제 (Ctrl+D)"><svg viewBox="0 0 16 16"><rect x="5" y="5" width="9" height="9" rx="1.5"/><path d="M11 5V3.5A1.5 1.5 0 0 0 9.5 2h-6A1.5 1.5 0 0 0 2 3.5v6A1.5 1.5 0 0 0 3.5 11H5"/></svg></button><button id="del" class="danger" title="삭제 (Delete)"><svg viewBox="0 0 16 16"><path d="M3 4.5h10M6.5 4.5V3h3v1.5M4.5 4.5l.6 8.5h5.8l.6-8.5M6.8 7v3.5M9.200 7v3.5"/></svg></button></div><i class="sep"></i><div class="grp"><select id="anim" title="선택한 개체의 효과" aria-label="개체 효과"><option value="">효과 없음</option><option value="fade">나타나기</option><option value="up">올라오기</option><option value="left">왼쪽에서</option><option value="right">오른쪽에서</option><option value="zoom">확대</option><option value="blur">흐림→선명</option><option value="wipe">닦아내기</option><option value="pulse">강조: 두근</option></select><select id="order" title="나타나는 순서" aria-label="나타나는 순서"><option value="">쪽과 함께</option><option value="1">클릭 1</option><option value="2">클릭 2</option><option value="3">클릭 3</option><option value="4">클릭 4</option><option value="5">클릭 5</option></select><select id="trans" title="이 쪽의 화면 전환" aria-label="이 쪽 전환"><option value="">전환: 덱 기본</option><option value="none">전환 없음</option><option value="fade">서서히</option><option value="slide">밀기</option><option value="zoom">확대</option><option value="up">위로</option><option value="wipe">닦아내기</option></select><button id="transall" title="고른 전환을 모든 쪽에 적용">모든 쪽</button></div><i class="sep"></i><button id="undo" title="되돌리기 (Ctrl+Z)"><svg viewBox="0 0 16 16"><path d="M3.5 6.5h6a3.5 3.5 0 0 1 0 7H6M3.5 6.5L6 4M3.5 6.5L6 9"/></svg></button><button id="help" title="단축키 안내">?</button><button id="save" class="primary" title="편집본 저장 (Ctrl+S)">저장</button><div class="help" id="helpbox">클릭 선택 · 드래그 이동 · 모서리 크기(글자 비례) · 더블클릭 또는 Enter 글 수정 · Ctrl+C / Ctrl+V 복사·붙여넣기 · Ctrl+D 복제 · Delete 삭제 · Ctrl+Z 되돌리기 · 방향키 미세이동(Shift 10px) · Ctrl+S 저장 · Esc 해제 · 효과·순서: 개체를 고른 뒤 선택 · 전환: 이 쪽(모든 쪽 버튼은 전체)</div></nav>
<div class="hint-toast" id="toast">← → 이동 &nbsp;·&nbsp; <kbd>G</kbd> 목차 &nbsp;·&nbsp; <kbd>L</kbd> 포인터 &nbsp;·&nbsp; <kbd>P</kbd> 펜 &nbsp;·&nbsp; <kbd>?</kbd> 전체 단축키 &nbsp;·&nbsp; <kbd>Esc</kbd> 종료</div>
<script>/*DECK_JS*/</script>
```

쪽 크기는 `--sw`×`--sh`(기본 A4 가로 297×210mm)로 고정이고 화면 폭에 맞춰 JS가 축소한다. 인쇄 설정은 선택한 크기(기본 A4 가로), 여백 없음, 배경 그래픽 켜기다. 모든 자원이 파일 안에 들어 있으므로(글꼴 링크 제외) 그대로 메일·공유폴더로 배포할 수 있다.

### CSS (`assets/deck.css`와 같음 — 코드 실행이 안 될 때만 옮겨 적는다)

```css
:root{--k:1;--accent:#F5821E;--accent-ink:#B85A06;--font:"Pretendard Variable",Pretendard,"Noto Sans KR","Malgun Gothic","맑은 고딕","Apple SD Gothic Neo",Arial,sans-serif;--font-head:var(--font);--sw:297mm;--sh:210mm;--blue:#005BAC;--slate:#56718F;--red:#D63B32;--red-ink:#b32a23;--ink:#111827;--muted:#405974;--line:#d6e0ea;--line-card:#c9d9e9;--pale:#edf4fb;--sky:#eaf2fa;--sky-soft:#edf5fe}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:#e8edf3;color:var(--ink);font-family:var(--font);font-size:max(9pt,calc(15pt*var(--k,1)));font-weight:400;line-height:1.5;word-break:keep-all}
button,a{font:inherit}a{color:inherit;text-decoration:none}button{cursor:pointer}
.toolbar{position:sticky;top:0;z-index:9;display:flex;flex-wrap:wrap;gap:4px;align-items:center;justify-content:center;padding:8px 12px;background:#fff;border-bottom:1px solid var(--line);font-size:max(9pt,calc(12.5pt*var(--k,1)))}
.toolbar .grp{display:flex;align-items:center;gap:2px}.toolbar .sep{width:1px;height:22px;margin:0 6px;background:var(--line)}
.toolbar button{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:36px;padding:0 12px;border:0;border-radius:9px;background:transparent;color:#2b3a4f;white-space:nowrap}.toolbar button:hover{background:#eef3f9}.toolbar button.ic{width:36px;padding:0;font-weight:700}
.toolbar svg{width:17px;height:17px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.toolbar .i-play path{fill:currentColor}.toolbar .counter{min-width:76px;font-weight:700;color:var(--blue);background:var(--pale)}
.toolbar .primary{margin-left:8px;padding:0 18px;background:var(--blue);color:#fff;font-weight:700}.toolbar .primary:hover{filter:brightness(.88)}.toolbar .i-stop{display:none}body.present .toolbar .i-play{display:none}body.present .toolbar .i-stop{display:inline}
.toolbar button.on{background:#e6effa;color:var(--blue);box-shadow:inset 0 0 0 1.5px var(--blue)}body.editing .toolbar .tools,body.editing .toolbar .sep-t{display:none}
#deck{padding:14px 16px 45px}.sheet-wrap{width:var(--sw);height:var(--sh);margin:0 auto 16px;position:relative;scroll-snap-align:start;scroll-margin-top:calc(var(--tbh,56px) + 14px)}html{scroll-snap-type:y mandatory}body.present,body.editing{scroll-snap-type:none}html:has(body.editing){scroll-snap-type:none}
.sheet{position:absolute;top:0;left:0;width:var(--sw);height:var(--sh);padding:12mm 14mm 10mm;background:#fff;display:flex;flex-direction:column;transform-origin:top left;box-shadow:0 4px 20px #15233518;overflow:hidden;border-top:2mm solid var(--blue);isolation:isolate}
.sheet.has-art::before{content:"";position:absolute;inset:0;background:var(--art) center/cover;opacity:.38;z-index:0;pointer-events:none}
.sheet>*{position:relative;z-index:1}
header,footer{display:flex;justify-content:space-between;gap:18px;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--muted);line-height:1.45}
header{align-items:center;font-weight:700;border-bottom:2px solid var(--blue);padding-bottom:8px;min-height:46px}
footer{margin-top:4mm;border-top:1px solid var(--line);padding-top:3mm}footer span:first-child{flex:1}footer span:last-child{white-space:nowrap;align-self:flex-end}
.section-lockup{display:flex;align-items:center;gap:13px}
.section-number{font-size:max(9pt,calc(19pt*var(--k,1)));line-height:1;padding:6px 10px;background:var(--blue);color:#fff;border-radius:4px}
.section-name{font-size:max(9pt,calc(17pt*var(--k,1)));font-weight:800;color:var(--blue)}
.page-context{font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700;color:var(--muted);background:rgba(255,255,255,.82);padding:5px 10px;border-radius:4px}
h2{margin:4.5mm 0 6mm;font-size:max(9pt,calc(27pt*var(--k,1)));line-height:1.23;font-weight:800;letter-spacing:-.7px}
h3{margin:0 0 12px;font-size:max(9pt,calc(18pt*var(--k,1)));line-height:1.35;letter-spacing:-.25px;font-weight:800}
p{margin:0 0 12px}p:last-child{margin-bottom:0}main{flex:1;min-height:0}b,strong{font-weight:700}
.eyebrow{display:block;color:var(--accent-ink);font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700;margin-bottom:9px}
.status{display:inline-block;border:1.5px solid currentColor;padding:4px 10px;font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700;white-space:nowrap;line-height:1.4;border-radius:4px}
.status.done{background:var(--blue);color:#fff;border-color:var(--blue)}
.status.pending,.status.planned{background:#f6f8fb;color:var(--muted)}.status.pending{border-style:dashed}.status.planned{border-style:dotted}
.state{display:inline-block;min-width:74px;text-align:center;white-space:nowrap;font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700;padding:5px 9px;line-height:1.2;border-radius:4px}
.state.complete{color:#fff;background:var(--blue);border:2px solid var(--blue)}
.state.live{color:var(--red-ink);background:#fff5f3;border:2px dashed var(--red)}
.intro,.learning,.next{padding:20px 24px;background:var(--pale)}
.intro{border-left:7px solid var(--blue);margin-bottom:22px}.intro h3{font-size:max(9pt,calc(21pt*var(--k,1)));margin-bottom:10px}
.learning{border-left:6px solid var(--blue);margin-top:24px}.learning b{font-size:max(9pt,calc(18pt*var(--k,1)));color:var(--blue)}.learning p{margin-top:8px;font-size:max(9pt,calc(14.5pt*var(--k,1)))}
.next{padding:14px 18px;margin-top:19px}.next b{font-size:max(9pt,calc(15pt*var(--k,1)));color:var(--blue)}.next p{font-size:max(9pt,calc(14pt*var(--k,1)));margin-top:5px}
.note{margin-top:16px;padding:12px 16px;border-left:3px solid var(--blue);background:var(--pale);color:#334155;font-size:max(9pt,calc(13pt*var(--k,1)));line-height:1.5}
.banner{display:flex;align-items:center;gap:22px;padding:17px 22px;margin-bottom:17px;background:var(--sky);border-left:7px solid var(--blue);border-radius:5px}
.banner>div{flex:1}.banner>div>span{display:block;margin-bottom:4px;font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700;color:var(--muted)}
.banner strong{display:block;font-size:max(9pt,calc(22pt*var(--k,1)));line-height:1.25;color:var(--blue)}.banner p{font-size:max(9pt,calc(14pt*var(--k,1)));line-height:1.5}
.band{display:flex;align-items:center;gap:20px;padding:16px 22px;margin-top:20px;background:var(--blue);color:#fff;border-radius:5px;font-size:max(9pt,calc(14pt*var(--k,1)))}.band b{font-size:max(9pt,calc(17pt*var(--k,1)));white-space:nowrap}
.three-cols,.facts{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}
.two-cols{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.fact{padding-bottom:18px;border-bottom:2px solid var(--line)}.fact>span{display:block;margin-bottom:10px;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--slate)}.fact>strong{display:block;font-size:max(9pt,calc(18pt*var(--k,1)))}.fact>p{margin-top:7px;font-size:max(9pt,calc(13pt*var(--k,1)))}
.partners{display:flex;gap:25px;align-items:flex-start;margin-top:25px;padding:22px 0;border-bottom:1px solid var(--line)}.partners div{font-size:max(9pt,calc(17pt*var(--k,1)));line-height:1.75;font-weight:700}.partners i{font-style:normal;color:var(--blue);padding:0 10px}
.bottom-line{margin-top:18px;font-size:max(9pt,calc(14pt*var(--k,1)));color:var(--muted)}
.plain{border-top:3px solid var(--blue);padding-top:17px;background:rgba(255,255,255,.87)}.plain p{font-size:max(9pt,calc(14.5pt*var(--k,1)));line-height:1.75;margin-bottom:18px}
.improve-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px 22px}
.improve{padding:15px 22px 18px;border:1.5px solid var(--line-card);border-left:5px solid var(--blue);border-radius:6px;background:rgba(255,255,255,.94)}
.improve.future{border:2px dashed var(--slate);background:var(--sky-soft)}
.improve-top{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:8px}.improve-top>span:first-child{font-size:max(9pt,calc(22pt*var(--k,1)));font-weight:800;color:var(--blue);line-height:1.2}
.improve h3{font-size:max(9pt,calc(19pt*var(--k,1)))}.improve p{font-size:max(9pt,calc(15pt*var(--k,1)));line-height:1.55}
.metrics{display:grid;grid-template-columns:1fr 1.12fr 1fr;gap:20px;margin-bottom:22px}
.metric{padding:18px 22px;border:1.5px solid var(--line);border-radius:7px;background:rgba(255,255,255,.93)}
.metric>span{font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700;color:var(--muted)}.metric strong{display:block;margin:8px 0;font-size:max(9pt,calc(45pt*var(--k,1)));font-weight:800;line-height:1.2;letter-spacing:-1px;color:var(--blue)}
.metric small{padding-left:5px;font-size:max(9pt,calc(15pt*var(--k,1)));font-weight:400;color:var(--ink)}.metric p{font-size:max(9pt,calc(13.5pt*var(--k,1)))}
.metric.primary{background:var(--blue);border:2px solid var(--blue);color:#fff}.metric.primary>span,.metric.primary strong,.metric.primary small{color:#fff}
.metric.forecast{background:#fff9f7;border:2px solid var(--red)}.metric.forecast>span,.metric.forecast strong{color:var(--red-ink)}
.outcomes{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.outcome{padding:20px 23px;border:2px solid var(--blue);border-radius:7px;background:rgba(255,255,255,.95)}.outcome.projected{border-style:dashed;background:var(--sky-soft)}
.outcome-top{display:flex;align-items:center;justify-content:space-between;gap:12px}.outcome-top h3{font-size:max(9pt,calc(23pt*var(--k,1)));margin:0}
.outcome-num{display:flex;align-items:baseline;gap:10px;margin:14px 0 7px}.outcome-num strong{font-size:max(9pt,calc(55pt*var(--k,1)));font-weight:800;line-height:1;letter-spacing:-2px;color:var(--blue)}.outcome-num span{font-size:max(9pt,calc(20pt*var(--k,1)));font-weight:700;color:var(--muted)}
.outcome-label{font-size:max(9pt,calc(13.5pt*var(--k,1)));color:var(--muted)}
.outcome-result{display:grid;grid-template-columns:.85fr 1.15fr;gap:15px;margin-top:18px;padding-top:16px;border-top:1px solid var(--line-card)}.outcome-result span{display:block;margin-bottom:7px;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--muted)}.outcome-result b{display:block;font-size:max(9pt,calc(22pt*var(--k,1)));line-height:1.3;white-space:nowrap;color:var(--blue)}
.total-band{display:flex;gap:22px;align-items:center;margin-top:22px;padding:17px 23px;background:var(--blue);color:#fff;border-radius:5px}.total-band>span,.total-band>p{font-size:max(9pt,calc(16pt*var(--k,1)));margin:0}.total-band>b{font-size:max(9pt,calc(28pt*var(--k,1)));line-height:1.15}.total-band strong{font-weight:800}
.target-grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.target{padding:25px;border:1.5px solid var(--line);border-radius:7px;background:rgba(255,255,255,.87)}.target.focus{border:2px solid var(--blue)}
.target h3{margin:16px 0 0;font-size:max(9pt,calc(24pt*var(--k,1)));color:var(--slate)}.target h3 strong{font-size:max(9pt,calc(50pt*var(--k,1)));letter-spacing:-2px;color:var(--blue)}
.bar{display:flex;width:100%;height:20px;margin:20px 0 22px;border:1px solid var(--line)}.bar span{display:block;background:var(--blue)}
.bar i{display:block;background:repeating-linear-gradient(135deg,#fff,#fff 6px,#dbe5ef 6px,#dbe5ef 8px)}.target p{font-size:max(9pt,calc(15pt*var(--k,1)));line-height:1.65}
table{width:100%;border-collapse:collapse;font-size:max(9pt,calc(14pt*var(--k,1)));line-height:1.5;background:rgba(255,255,255,.93)}
th{background:var(--blue);color:#fff;text-align:left;padding:11px 15px;font-weight:700}td{padding:11px 15px;border-bottom:1px solid #cbd7e4}
th:not(:first-child),td:not(:first-child){text-align:center;white-space:nowrap}table .left{text-align:left;white-space:normal}
tr.tint{background:#fff7f4}tr.total{background:#eaf2fa;font-weight:700}.row-note{display:block;margin-top:3px;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--muted)}
.milestones{display:flex;align-items:center;gap:15px;margin-top:22px}.milestones div{flex:1;border-top:3px solid var(--blue);padding-top:12px}.milestones b{display:block;font-size:max(9pt,calc(16pt*var(--k,1)));color:var(--blue)}.milestones span{display:block;margin-top:4px;font-size:max(9pt,calc(13pt*var(--k,1)))}.milestones i{font-size:max(9pt,calc(22pt*var(--k,1)));font-style:normal;color:var(--blue)}
.timeline article{display:grid;grid-template-columns:120px 1fr 90px;gap:20px;padding:16px 0;border-bottom:1px solid var(--line);align-items:start}.timeline article:first-child{padding-top:0}
.timeline time{font-size:max(9pt,calc(15pt*var(--k,1)));color:var(--blue);font-weight:700}.timeline h3{font-size:max(9pt,calc(17pt*var(--k,1)));margin-bottom:4px}.timeline p{font-size:max(9pt,calc(14.5pt*var(--k,1)));line-height:1.6}.timeline .status{text-align:center}
.day-flow{display:grid;grid-template-columns:1fr .8fr 1fr;gap:7px}.day-flow div{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:17px 22px;background:var(--blue);color:#fff}.day-flow .lunch{background:var(--slate)}.day-flow time{font-size:max(9pt,calc(16pt*var(--k,1)));font-weight:700;white-space:nowrap}.day-flow b{font-size:max(9pt,calc(14pt*var(--k,1)))}
.callout{display:flex;justify-content:space-between;gap:15px;padding:18px 0 22px;margin-bottom:20px;border-bottom:1px solid var(--line)}.callout b{color:var(--blue);font-size:max(9pt,calc(17pt*var(--k,1)))}.callout span{align-self:center;font-size:max(9pt,calc(13pt*var(--k,1)))}
.tour{display:grid;grid-template-columns:1.1fr 1fr;gap:28px}.tour figure{margin:0}.tour img{display:block;width:100%;height:305px;object-fit:cover}.tour figcaption{margin-top:10px;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--muted)}
.tour-list{background:rgba(255,255,255,.8)}.tour-list article{display:flex;gap:15px;padding-bottom:18px}.tour-list article:last-child{padding-bottom:0}.tour-list>article>span{font-size:max(9pt,calc(20pt*var(--k,1)));font-weight:800;color:var(--blue)}.tour-list h3{font-size:max(9pt,calc(18pt*var(--k,1)));margin-bottom:4px}.tour-list p{font-size:max(9pt,calc(14.5pt*var(--k,1)))}
.board{padding:23px;border:2px solid var(--line);border-radius:7px;background:rgba(255,255,255,.87)}.board.solid{border-color:var(--blue)}.board.dashed{border:2px dashed var(--slate)}
.experiment-top{display:flex;justify-content:space-between;gap:20px;margin-bottom:14px;align-items:flex-start}.experiment-top h3{margin:0;font-size:max(9pt,calc(19pt*var(--k,1)))}
.experiment-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}.experiment-grid>div{border-left:3px solid var(--blue);padding-left:15px}.experiment-grid b{display:block;margin-bottom:7px;font-size:max(9pt,calc(15pt*var(--k,1)));color:var(--blue)}.experiment-grid p{font-size:max(9pt,calc(14pt*var(--k,1)));line-height:1.5}
.experiment-meta{display:flex;justify-content:space-between;gap:20px;margin-top:15px;padding-top:14px;border-top:1px solid var(--line)}.experiment-meta p{margin:0;font-size:max(9pt,calc(13pt*var(--k,1)))}.experiment-meta b{display:block;color:var(--slate)}
.curriculum-simple{display:grid;grid-template-columns:1.1fr 90px 1fr;gap:18px;align-items:stretch;margin-top:15px}
.demand-inputs{display:grid;gap:22px}.demand-inputs article{padding:24px;background:rgba(255,255,255,.94);border:1.5px solid var(--line-card);border-left:6px solid var(--blue);border-radius:6px}.demand-inputs h3{font-size:max(9pt,calc(23pt*var(--k,1)));margin-bottom:12px}.demand-inputs p{font-size:max(9pt,calc(16pt*var(--k,1)));line-height:1.65}
.demand-arrow{display:flex;flex-direction:column;justify-content:center;align-items:center;gap:10px;color:var(--blue)}.demand-arrow span{font-size:max(9pt,calc(14pt*var(--k,1)));font-weight:700;white-space:nowrap}.demand-arrow b{font-size:max(9pt,calc(38pt*var(--k,1)));line-height:1}
.curriculum-result{display:flex;flex-direction:column;justify-content:center;padding:28px;border:2px dashed var(--blue);border-radius:7px;background:var(--sky-soft)}
.curriculum-result .status{align-self:flex-start;margin-bottom:20px;color:var(--blue);border-color:var(--blue)}.curriculum-result h3{margin:0 0 22px;font-size:max(9pt,calc(28pt*var(--k,1)));line-height:1.3;color:var(--blue)}.curriculum-result ul{margin:0;padding-left:23px;font-size:max(9pt,calc(16pt*var(--k,1)));line-height:1.85}.curriculum-result li::marker{color:var(--blue)}
.feedback{display:flex;gap:22px;align-items:center;margin-top:27px;padding:20px 24px;border-radius:5px;background:var(--blue);color:#fff;font-size:max(9pt,calc(16pt*var(--k,1)))}.feedback b{white-space:nowrap;font-size:max(9pt,calc(17pt*var(--k,1)))}
.year-caption{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;font-size:max(9pt,calc(14pt*var(--k,1)));color:var(--muted)}.year-caption b{color:var(--blue);font-size:max(9pt,calc(16pt*var(--k,1)))}
.years{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.year{padding:19px 23px 17px;border:2px solid var(--blue);border-radius:7px;background:rgba(255,255,255,.96)}.year.current{border-style:dashed;background:var(--sky-soft)}
.year-top{display:flex;align-items:baseline;justify-content:space-between;gap:12px}.year h3{margin:0;font-size:max(9pt,calc(25pt*var(--k,1)))}.year-top>span{font-size:max(9pt,calc(14pt*var(--k,1)));color:var(--muted)}
.year-count{display:flex;align-items:baseline;gap:10px;margin:12px 0 8px;color:var(--blue)}.year-count strong{font-size:max(9pt,calc(57pt*var(--k,1)));line-height:1;font-weight:800;letter-spacing:-2px}.year-count span{font-size:max(9pt,calc(21pt*var(--k,1)))}.year>p{margin:0;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--muted)}
.target-band{display:flex;justify-content:space-between;align-items:center;margin-top:18px;padding:14px 25px;background:var(--blue);color:#fff;border-radius:6px}.target-band>div>b{font-size:max(9pt,calc(20pt*var(--k,1)))}.target-band p{margin:5px 0 0;font-size:max(9pt,calc(13.5pt*var(--k,1)))}.target-band>strong{font-size:max(9pt,calc(42pt*var(--k,1)));line-height:1.1;font-weight:800;white-space:nowrap}.target-band>strong>span{font-size:max(9pt,calc(25pt*var(--k,1)));margin-left:5px}
.list-box{display:flex;gap:26px;align-items:center;margin-top:16px;padding:14px 22px;background:rgba(255,255,255,.93);border:1px solid var(--line-card);border-radius:5px}.list-box>b{font-size:max(9pt,calc(15pt*var(--k,1)));color:var(--blue);white-space:nowrap}.list-box p{margin:0;font-size:max(9pt,calc(15pt*var(--k,1)));line-height:1.6;font-weight:700}
.closing-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}
.action{position:relative;padding:8px 14px 0;border-top:5px solid var(--blue);border-radius:5px;background:rgba(255,255,255,.87)}
.action-number{position:absolute;right:14px;top:10px;font-size:max(9pt,calc(26pt*var(--k,1)));font-weight:800;line-height:1.15;color:#8da5bd}
.action h3{margin:12px 0 14px;font-size:max(9pt,calc(20pt*var(--k,1)))}.action p{margin-bottom:13px;font-size:max(9pt,calc(14pt*var(--k,1)));line-height:1.5}.action p b{display:block;font-size:max(9pt,calc(13.5pt*var(--k,1)));color:var(--blue)}.action-foot{padding-top:10px;border-top:1px solid var(--line);font-size:max(9pt,calc(13pt*var(--k,1)));line-height:1.5;color:var(--muted)}
.cover{padding:14mm 16mm 12mm;border-top:none;background:linear-gradient(130deg,#fff 0%,#fff 72%,var(--sky-soft) 72%)}
.cover-top{display:flex;justify-content:space-between;color:var(--blue);font-size:max(9pt,calc(16pt*var(--k,1)));font-weight:700}.cover-top span{color:var(--slate);font-size:max(9pt,calc(14pt*var(--k,1)))}
.cover-label{margin:17mm 0 6mm;font-size:max(9pt,calc(17pt*var(--k,1)));font-weight:700;color:var(--slate)}
.cover h1{margin:0;font-size:max(9pt,calc(42pt*var(--k,1)));line-height:1.3;letter-spacing:-1.3px;font-weight:800}.cover h1 em{font-style:normal;color:var(--blue)}
.cover-sub{margin-top:6mm;font-size:max(9pt,calc(24pt*var(--k,1)));line-height:1.45;font-weight:700}
.cover-route{display:flex;gap:23px;margin-top:auto;padding:25px 0;border-top:2px solid var(--blue);border-bottom:1px solid var(--line);align-items:center;background:rgba(255,255,255,.85)}
.cover-route div{flex:1}.cover-route b{display:block;margin-bottom:3px;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--accent-ink)}.cover-route strong{display:block;font-size:max(9pt,calc(21pt*var(--k,1)))}.cover-route span{display:block;margin-top:7px;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--muted)}.cover-route i{font-size:max(9pt,calc(25pt*var(--k,1)));font-style:normal;color:var(--blue)}
.cover-bottom{display:flex;justify-content:space-between;margin-top:8mm;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--muted)}
.thanks{border-top:0;padding:14mm 16mm 13mm}.thanks.has-art::before{opacity:.65}
.thanks-top,.thanks-bottom{display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:max(9pt,calc(14pt*var(--k,1)))}.thanks-top>span:first-child{font-weight:700;color:var(--blue)}
.thanks-main{flex:1;display:flex;flex-direction:column;justify-content:center;padding-bottom:18mm}
.thanks-rule{width:95px;height:6px;background:var(--blue);border-right:19px solid var(--accent)}
.thanks-main h2{margin:19px 0 20px;font-size:max(9pt,calc(64pt*var(--k,1)));line-height:1.2;letter-spacing:-2px;color:var(--blue)}.thanks-main p{margin:0;font-size:max(9pt,calc(23pt*var(--k,1)));font-weight:700;color:var(--ink)}
.thanks-bottom{border-top:1px solid var(--line);padding-top:7mm}
body.present #deck{padding-top:14px}body.present .sheet-wrap{display:none}body.present .sheet-wrap.active{display:block}
@page{size:A4 landscape;margin:0}/* 크기를 바꾸면 위 --sw·--sh와 함께 예: size:338mm 190mm */
@media print{html{scroll-behavior:auto}body{background:#fff}#deck{padding:0}.toolbar{display:none!important}
.sheet-wrap,body.present .sheet-wrap{display:block!important;width:var(--sw)!important;height:var(--sh)!important;margin:0!important;overflow:hidden;break-after:page;page-break-after:always}
.sheet-wrap:last-child{break-after:auto;page-break-after:auto}.sheet{position:relative;transform:none!important;box-shadow:none;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.toolbar{flex-wrap:wrap}.toolbar .edit-only,.toolbar .edit-hint{display:none}body.editing .toolbar .edit-only{display:inline-block}body.editing .toolbar .edit-hint{display:inline}
.toolbar .edit-hint{font-size:max(9pt,calc(11pt*var(--k,1)));color:var(--slate)}.toolbar .edit-on,body.present .toolbar #mode{background:var(--red);color:#fff}.toolbar .edit-on:hover,body.present .toolbar #mode:hover{background:#b8302a}
.sheet>.edit-box{position:absolute;z-index:60;border:1.5px solid #1a73e8;pointer-events:none;box-sizing:border-box}.edit-box.typing{border-style:dashed}
.edit-box i{position:absolute;width:11px;height:11px;background:#fff;border:1.5px solid #1a73e8;border-radius:2px;pointer-events:auto}
.edit-box i[data-h=nw]{left:-6px;top:-6px;cursor:nwse-resize}.edit-box i[data-h=ne]{right:-6px;top:-6px;cursor:nesw-resize}.edit-box i[data-h=sw]{left:-6px;bottom:-6px;cursor:nesw-resize}.edit-box i[data-h=se]{right:-6px;bottom:-6px;cursor:nwse-resize}.edit-box i[data-h=w]{left:-6px;top:calc(50% - 6px);cursor:ew-resize}.edit-box i[data-h=e]{right:-6px;top:calc(50% - 6px);cursor:ew-resize}
body.editing .sheet{cursor:default}body.editing .sheet [contenteditable=true]{outline:2px solid #1a73e8;cursor:text;-webkit-user-select:text;user-select:text}
.sheet>.tbox{position:absolute;left:60mm;top:60mm;z-index:5;min-width:40px;padding:2px 4px;font-size:max(9pt,calc(20pt*var(--k,1)));font-weight:700;line-height:1.4;white-space:pre-wrap;color:var(--ink)}
@media print{.edit-box{display:none!important}}
.edit-bar{display:none;position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:30;max-width:calc(100vw - 24px);align-items:center;gap:4px;padding:6px;background:rgba(255,255,255,.97);border:1px solid #e3e9f0;border-radius:14px;box-shadow:0 10px 30px #0f1f3a29,0 1px 3px #0f1f3a1f;font-size:max(9pt,calc(12pt*var(--k,1)))}
body.editing .edit-bar{display:flex}.edit-bar .grp{display:flex;align-items:center;gap:2px}.edit-bar .sep{flex:none;width:1px;height:20px;margin:0 4px;background:#e3e9f0}
.edit-bar button{display:inline-flex;align-items:center;justify-content:center;min-width:34px;height:34px;padding:0 9px;border:0;border-radius:9px;background:transparent;color:#2b3a4f;font-size:max(9pt,calc(12pt*var(--k,1)));line-height:1;white-space:nowrap}
.edit-bar button:hover{background:#eef3f9}.edit-bar button:active{background:#dde8f4}.edit-bar svg{width:17px;height:17px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.edit-bar .txt{gap:5px;font-weight:700;color:var(--blue)}.edit-bar .danger:hover{background:#fdecea;color:var(--red-ink)}
.edit-bar .primary{margin-left:2px;padding:0 16px;background:var(--blue);color:#fff;font-weight:700}.edit-bar .primary:hover{background:#00498a}
.edit-bar input[type=color]{-webkit-appearance:none;appearance:none;width:26px;height:26px;margin:4px;padding:0;border:2px solid #fff;border-radius:50%;box-shadow:0 0 0 1px #cfd8e3;background:none;cursor:pointer}
.edit-bar input[type=color]::-webkit-color-swatch-wrapper{padding:0}.edit-bar input[type=color]::-webkit-color-swatch{border:0;border-radius:50%}
.edit-bar .help{display:none;position:absolute;left:0;right:0;bottom:calc(100% + 8px);padding:12px 16px;background:#1b2a3f;color:#e8eef6;border-radius:12px;font-size:max(9pt,calc(10.5pt*var(--k,1)));line-height:1.7;box-shadow:0 10px 30px #0f1f3a40}.edit-bar.help-on .help{display:block}
.hint-toast{display:none;position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:40;padding:10px 20px;border-radius:999px;background:rgba(17,24,39,.88);color:#fff;font-size:max(9pt,calc(13pt*var(--k,1)));white-space:nowrap;opacity:0;transition:opacity .3s;pointer-events:none}.hint-toast kbd{font:inherit;font-weight:700;padding:1px 8px;border:1px solid #ffffff80;border-radius:5px}body.present .hint-toast{display:block}.hint-toast.on{opacity:1}
body.present{background:#000;overflow:hidden}body.present #deck{display:flex;align-items:center;justify-content:center;height:100vh;padding:0}body.present .sheet-wrap{margin:0}
body.present .toolbar{position:fixed;top:0;left:0;right:0;opacity:0;transform:translateY(-100%);pointer-events:none;transition:opacity .15s,transform .15s;box-shadow:0 6px 24px #0f1f3a40}body.present .toolbar.show{opacity:1;transform:none;pointer-events:auto}body.present .edit-bar,body.present .toolbar #edit,body.present .toolbar .print{display:none}
#count{cursor:pointer}.toolbar .laser{display:none}body.present .toolbar .laser{display:inline-flex}
#outline{display:none;position:fixed;top:0;right:0;bottom:0;width:min(380px,92vw);z-index:50;background:#fff;box-shadow:-10px 0 30px #0f1f3a40;overflow:auto;padding:0 0 24px;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--ink)}#outline.open{display:block}
#outline .ttl{position:sticky;top:0;padding:16px 20px 10px;background:#fff;border-bottom:1px solid var(--line);font-size:max(9pt,calc(15pt*var(--k,1)));font-weight:800}
#outline h4{margin:0;padding:12px 20px 4px;font-size:max(9pt,calc(12pt*var(--k,1)));color:var(--blue);cursor:pointer}#outline h4:hover{background:var(--pale)}
#outline a{display:flex;gap:10px;padding:7px 20px 7px 28px;line-height:1.4;cursor:pointer}#outline a:hover{background:var(--pale)}#outline a b{min-width:2em;color:var(--slate)}#outline a.cur{background:var(--pale);color:var(--blue);font-weight:700}
.ink{position:absolute;left:0;top:0;width:100%;height:100%;z-index:5;pointer-events:none;touch-action:none;mix-blend-mode:multiply}body.pen .ink{pointer-events:auto;cursor:crosshair}
body.editing .toolbar #pn{display:none}

#keys{display:none;position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:55;width:min(1000px,94vw);max-height:92vh;overflow:auto;padding:16px 22px 18px;background:#fff;border-radius:14px;box-shadow:0 20px 60px #0f1f3a66;font-size:max(9pt,calc(11.5pt*var(--k,1)));line-height:1.35;color:var(--ink)}#keys.open{display:block}#keys .kh-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid var(--line)}#keys h4{margin:0;font-size:max(9pt,calc(14pt*var(--k,1)))}#keys .kh-top span{font-size:max(9pt,calc(10.5pt*var(--k,1)));color:var(--slate)}#keys .cols{column-count:3;column-gap:26px}#keys section{break-inside:avoid;margin:0 0 12px}#keys .sub{margin:0 0 5px;font-size:max(9pt,calc(11pt*var(--k,1)));font-weight:800;color:var(--blue)}#keys dl{display:grid;grid-template-columns:max-content 1fr;gap:4px 10px;margin:0}#keys dt{white-space:nowrap;font-weight:700}#keys dd{margin:0;color:var(--muted)}#keys kbd{display:inline-block;min-width:22px;text-align:center;font:inherit;font-size:max(9pt,calc(10.5pt*var(--k,1)));font-weight:700;padding:0 6px;border:1px solid var(--line);border-bottom-width:2px;border-radius:5px;background:#f6f8fb}@media(max-width:820px){#keys .cols{column-count:2}}@media(max-width:520px){#keys .cols{column-count:1}}
#penbar{position:fixed;left:50%;bottom:16px;z-index:45;display:none;align-items:center;gap:2px;padding:4px 6px;background:rgba(17,24,39,.92);color:#e8eef6;border-radius:999px;box-shadow:0 8px 24px #0005;font-size:max(9pt,calc(11.5pt*var(--k,1)));transform:translateX(-50%);transition:opacity .2s,transform .2s}body.pen #penbar{display:flex}#blank{display:none;position:fixed;inset:0;z-index:90;cursor:none}#blank.on{display:block}.edit-bar .primary.dirty::after{content:"";width:7px;height:7px;margin-left:7px;border-radius:50%;background:#ffd166}#trail{position:fixed;inset:0;z-index:59;pointer-events:none}#penbar.hide{opacity:0;transform:translate(-50%,14px);pointer-events:none}
#penbar button{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;padding:0;border:0;border-radius:50%;background:transparent;color:#e8eef6;cursor:pointer}#penbar button:hover{background:#ffffff22}#penbar svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
#penbar i{display:block;width:16px;height:16px;border-radius:50%}#penbar i.hl{width:18px;height:10px;border-radius:3px;background:#ffd600}#penbar button.on{box-shadow:inset 0 0 0 2px #fff}#penbar .sep{width:1px;height:18px;margin:0 4px;background:#ffffff33}#penbar b{min-width:46px;text-align:center;font-weight:700}#penbar .off{color:#ff8a80}#penbar .wipe{width:auto;margin-left:2px;padding:0 12px;border-radius:999px;background:var(--red);color:#fff;font:inherit;font-size:max(9pt,calc(11pt*var(--k,1)));font-weight:700;white-space:nowrap}#penbar .wipe:hover{background:#b8302a}#penbar .off:hover{background:#d63b3240}body.pen .hint-toast{bottom:68px}

#laser{display:none;position:fixed;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;background:radial-gradient(circle,#ff2a1f 0 32%,#ff2a1f80 34% 58%,#ff2a1f00 72%);pointer-events:none;z-index:60}
body.present{-webkit-user-select:none;user-select:none}body.present.laser #deck,body.present.laser #deck *{cursor:none!important}body.present.laser #laser{display:block}
h1,h2,.statement blockquote,.div-num{font-family:var(--font-head)}
#fsnote{display:none;position:fixed;left:50%;top:16px;transform:translateX(-50%);z-index:70;align-items:center;gap:10px;max-width:calc(100vw - 24px);padding:9px 10px 9px 18px;background:#1b2a3f;color:#fff;border-radius:12px;box-shadow:0 10px 30px #0006;font-size:max(9pt,calc(12.5pt*var(--k,1)))}body.present #fsnote.on{display:flex}#fsnote button{flex:none;height:32px;padding:0 13px;border:0;border-radius:8px;background:#fff;color:#1b2a3f;font:inherit;font-weight:700;cursor:pointer}#fsnote button.x{background:transparent;color:#cbd5e1}
@media print{.edit-bar,.hint-toast,#outline,#laser,.ink,#keys,#penbar,#trail,#blank,#fsnote{display:none!important}body.present{background:#fff!important;overflow:visible}body.present #deck{display:block!important;height:auto!important}}
/* ===== 레이아웃 보강: 세로 배치 · P~X 유형 ===== */
main.v-center{display:flex;flex-direction:column;justify-content:center}main.v-spread{display:flex;flex-direction:column;justify-content:space-between}
.split{display:grid;grid-template-columns:1.5fr 1fr;gap:28px;align-items:start}.split.even{grid-template-columns:1fr 1fr}.split.rev{grid-template-columns:1fr 1.5fr}
.side{padding:20px 22px;background:var(--pale);border-left:6px solid var(--blue)}.side h3{font-size:max(9pt,calc(17pt*var(--k,1)));margin-bottom:8px}.side p,.side li{font-size:max(9pt,calc(14pt*var(--k,1)));line-height:1.6}.side ul{margin:0;padding-left:20px}
.trend svg{display:block;width:100%;height:auto;overflow:visible}.trend .gl{stroke:var(--line);stroke-width:1.5}.trend .ln{fill:none;stroke:var(--blue);stroke-width:5;stroke-linejoin:round;stroke-linecap:round}.trend .ln.fc{stroke:var(--red);stroke-dasharray:12 9}
.trend .pt{fill:#fff;stroke:var(--blue);stroke-width:4}.trend .pt.fc{stroke:var(--red)}
.trend-x{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;margin-top:8px;text-align:center;font-size:max(9pt,calc(13pt*var(--k,1)));color:var(--muted)}.trend-x b{display:block;font-size:max(9pt,calc(18pt*var(--k,1)));color:var(--blue)}.trend-x .fc b{color:var(--red-ink)}
.colchart{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:22px;align-items:end;height:280px;padding:0 12px;border-bottom:2px solid var(--ink)}
.colchart>div{display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%}.colchart b{margin-bottom:6px;font-size:max(9pt,calc(18pt*var(--k,1)));color:var(--blue)}.colchart i{display:block;width:60%;background:var(--blue);border-radius:4px 4px 0 0}
.colchart .mute b{color:var(--slate)}.colchart .mute i{background:var(--line-card)}.colchart .fc b{color:var(--red-ink)}.colchart .fc i{background:repeating-linear-gradient(135deg,#fff,#fff 6px,#fff5f3 6px,#fff5f3 12px);border:2px dashed var(--red);border-bottom:0}
.col-x{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:22px;padding:8px 12px 0;text-align:center;font-size:max(9pt,calc(13.5pt*var(--k,1)));color:var(--muted)}
.summary{display:grid;grid-template-columns:1fr 1.3fr;gap:26px;align-items:stretch}
.summary-key{display:flex;flex-direction:column;justify-content:center;padding:28px;background:var(--blue);color:#fff;border-radius:7px}.summary-key span{font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700}.summary-key strong{display:block;margin-top:12px;font-size:max(9pt,calc(25pt*var(--k,1)));line-height:1.38;font-weight:800}
.summary-why{display:grid;gap:14px}.summary-why article{display:flex;gap:16px;align-items:flex-start;padding:14px 18px;border:1.5px solid var(--line-card);border-left:5px solid var(--blue);border-radius:6px;background:rgba(255,255,255,.94)}
.summary-why article>b{font-size:max(9pt,calc(22pt*var(--k,1)));line-height:1.2;color:var(--blue);font-weight:800}.summary-why h3{margin-bottom:4px;font-size:max(9pt,calc(17pt*var(--k,1)))}.summary-why p{font-size:max(9pt,calc(14pt*var(--k,1)));line-height:1.5}
.ask{display:flex;gap:20px;align-items:center;margin-top:20px;padding:14px 22px;border:2px solid var(--blue);border-radius:5px;font-size:max(9pt,calc(15pt*var(--k,1)))}.ask b{color:var(--blue);font-size:max(9pt,calc(17pt*var(--k,1)));white-space:nowrap}
.options{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:20px}
.option{display:flex;flex-direction:column;padding:18px 22px;border:1.5px solid var(--line-card);border-radius:7px;background:rgba(255,255,255,.94)}.option.rec{border:2.5px solid var(--blue);background:var(--sky-soft)}
.option-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}.option-top>span:first-child{font-size:max(9pt,calc(14pt*var(--k,1)));font-weight:800;color:var(--slate)}.option.rec .option-top>span:first-child{color:var(--blue)}
.option h3{margin-bottom:10px;font-size:max(9pt,calc(19pt*var(--k,1)))}.option dl{display:grid;grid-template-columns:auto 1fr;gap:8px 14px;margin:auto 0 0;padding-top:12px;border-top:1px solid var(--line-card);font-size:max(9pt,calc(14pt*var(--k,1)))}.option dt{font-weight:700;color:var(--muted)}.option dd{margin:0}
.org{display:flex;flex-direction:column;align-items:center}
.org-top{min-width:40%;padding:14px 24px;text-align:center;background:var(--blue);color:#fff;border-radius:6px}.org-top span{display:block;font-size:max(9pt,calc(13pt*var(--k,1)))}.org-top strong{font-size:max(9pt,calc(20pt*var(--k,1)))}
.org-line{width:2px;height:22px;background:var(--blue)}
.org-row{position:relative;display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:18px;width:100%;padding-top:22px}
.org-row::before{content:"";position:absolute;top:0;left:calc(50% / var(--n,3));right:calc(50% / var(--n,3));height:2px;background:var(--blue)}
.org-row>div{position:relative;padding:14px 16px;border:1.5px solid var(--line-card);border-top:4px solid var(--blue);border-radius:6px;background:rgba(255,255,255,.95);text-align:center}
.org-row>div::before{content:"";position:absolute;top:-26px;left:50%;width:2px;height:22px;background:var(--blue)}
.org-row strong{display:block;font-size:max(9pt,calc(17pt*var(--k,1)))}.org-row span{display:block;margin-top:4px;font-size:max(9pt,calc(13pt*var(--k,1)));line-height:1.45;color:var(--muted)}
.org-base{width:100%;margin-top:20px;padding:13px 22px;text-align:center;background:var(--pale);border:1.5px dashed var(--slate);border-radius:6px;font-size:max(9pt,calc(15pt*var(--k,1)))}.org-base b{margin-right:12px;color:var(--blue)}
.funnel{display:flex;align-items:stretch}
.funnel .st{flex:1;display:flex;flex-direction:column;align-items:center;text-align:center}.funnel .st>span{font-size:max(9pt,calc(14pt*var(--k,1)));font-weight:700;color:var(--muted)}
.funnel .st strong{margin:6px 0 10px;font-size:max(9pt,calc(34pt*var(--k,1)));line-height:1.1;font-weight:800;color:var(--blue)}.funnel .st strong small{margin-left:3px;font-size:max(9pt,calc(15pt*var(--k,1)));font-weight:400;color:var(--ink)}
.funnel .bx{display:flex;align-items:flex-end;width:78%;height:150px}.funnel .bx i{display:block;width:100%;background:var(--blue);border-radius:4px 4px 0 0}.funnel .fc strong{color:var(--red-ink)}.funnel .fc .bx i{background:#fff5f3;border:2px dashed var(--red);border-bottom:0}
.funnel .rate{flex:0 0 100px;display:flex;flex-direction:column;justify-content:center;align-items:center;font-size:max(9pt,calc(12pt*var(--k,1)));line-height:1.4;color:var(--slate);text-align:center}.funnel .rate b{font-size:max(9pt,calc(18pt*var(--k,1)));color:var(--blue)}.funnel .rate::before{content:"→";font-size:max(9pt,calc(22pt*var(--k,1)));color:var(--blue)}
.ba{display:grid;grid-template-columns:1fr 70px 1fr;gap:14px;align-items:stretch}
.ba>div{padding:22px 24px;border-radius:7px}.ba .before{background:#f2f5f9;border:1.5px solid var(--line)}.ba .after{background:var(--sky-soft);border:2px solid var(--blue)}.ba .before .eyebrow{color:var(--slate)}
.ba ul{margin:0;padding-left:22px;font-size:max(9pt,calc(15.5pt*var(--k,1)));line-height:1.8}.ba .after li::marker{color:var(--blue)}.ba>b{display:flex;align-items:center;justify-content:center;font-size:max(9pt,calc(36pt*var(--k,1)));color:var(--blue)}
.divider{flex-direction:row;align-items:center;padding:0;border-top:0;background:#fff}
.div-num{display:flex;align-items:center;justify-content:center;align-self:stretch;width:34%;background:var(--blue);color:#fff;font-size:max(9pt,calc(110pt*var(--k,1)));font-weight:800;line-height:1}
.div-body{flex:1;padding:0 18mm}.div-body>span{font-size:max(9pt,calc(15pt*var(--k,1)));font-weight:700;color:var(--slate)}.divider h2{margin:8px 0 20px;font-size:max(9pt,calc(40pt*var(--k,1)));color:var(--blue)}.div-body ul{margin:0;padding-left:22px;font-size:max(9pt,calc(17pt*var(--k,1)));line-height:1.85}
.statement{display:flex;flex-direction:column;justify-content:center;height:100%;padding:0 5%}
.statement blockquote{margin:0;padding-left:28px;border-left:8px solid var(--blue);font-size:max(9pt,calc(31pt*var(--k,1)));line-height:1.45;font-weight:800;letter-spacing:-.6px}.statement blockquote em{font-style:normal;color:var(--blue)}.statement p{margin:22px 0 0 36px;font-size:max(9pt,calc(16pt*var(--k,1)));color:var(--muted)}
.press{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:22px;align-items:start}
.clip{padding:16px 22px 20px;background:#fff;border:1px solid var(--line);box-shadow:0 6px 18px #1523351a}.clip.lead{border-top:4px solid var(--blue)}
.clip-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:12px;padding:6px 0;border-top:1.5px solid var(--ink);border-bottom:1px solid var(--ink);font-size:max(9pt,calc(13pt*var(--k,1)))}.clip-head b{font-size:max(9pt,calc(14.5pt*var(--k,1)))}.clip-head time{color:var(--muted);white-space:nowrap}
.clip h3{font-size:max(9pt,calc(19pt*var(--k,1)));line-height:1.4}.clip p{font-size:max(9pt,calc(14pt*var(--k,1)));line-height:1.65;color:#334155}
mark{padding:0 3px;background:var(--sky);color:inherit;border-radius:2px}
/* 표지 보강 · 목차 · 밀도 배지 */
.cover-tag{display:inline-block;margin-left:12px;padding:2px 10px;border:1.5px solid currentColor;border-radius:4px;font-size:max(9pt,calc(12pt*var(--k,1)));font-weight:700;line-height:1.4;vertical-align:3px}
.cover-bottom{align-items:flex-end;gap:20px}.cover-bottom .who{text-align:left;line-height:1.5}.cover-bottom .who b{display:block;font-size:max(9pt,calc(16pt*var(--k,1)));color:var(--ink)}
.cover.simple{background:#fff;border-top:2mm solid var(--blue)}.cover.simple .cover-label{margin-top:auto}.cover.simple h1{font-size:max(9pt,calc(48pt*var(--k,1)))}.cover.simple .cover-sub{margin-bottom:auto}.cover.simple .cover-bottom{padding-top:6mm;border-top:2px solid var(--blue)}
.cover.stripe{flex-direction:row;padding:0;background:#fff}
.cover-side{display:flex;flex-direction:column;align-items:flex-start;width:34%;padding:14mm 12mm 12mm;background:var(--blue);color:#fff}.cs-org{font-size:max(9pt,calc(18pt*var(--k,1)));font-weight:800}.cs-date{margin:6px 0 14px;font-size:max(9pt,calc(14pt*var(--k,1)))}
.cs-who{margin-top:auto;font-size:max(9pt,calc(13.5pt*var(--k,1)));line-height:1.6}.cs-who b{display:block;font-size:max(9pt,calc(18pt*var(--k,1)))}
.cover-main{flex:1;display:flex;flex-direction:column;justify-content:center;padding:14mm 16mm}.cover.stripe .cover-label{margin:0 0 6mm}
.agenda-page{padding:14mm 18mm 10mm}
.agenda-top{display:flex;justify-content:space-between;align-items:baseline;padding-bottom:8px;border-bottom:3px solid var(--blue)}.agenda-top span:first-child{font-size:max(9pt,calc(30pt*var(--k,1)));font-weight:800;color:var(--blue)}.agenda-top span:last-child{font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700;color:var(--muted)}
.agenda{display:flex;flex-direction:column;justify-content:center;padding:4mm 0}
.agenda a{display:grid;grid-template-columns:90px 1fr auto;align-items:center;gap:20px;padding:16px 8px;border-bottom:1px solid var(--line);cursor:pointer}.agenda a:hover{background:var(--pale)}
.agenda a>b{font-size:max(9pt,calc(30pt*var(--k,1)));line-height:1;font-weight:800;color:var(--blue)}.agenda strong{display:block;font-size:max(9pt,calc(22pt*var(--k,1)));font-weight:800}.agenda span{display:block;margin-top:3px;font-size:max(9pt,calc(14pt*var(--k,1)));color:var(--muted)}.agenda em{font-style:normal;font-size:max(9pt,calc(14pt*var(--k,1)));font-weight:700;color:var(--slate);white-space:nowrap}
.dens{display:none;position:absolute;top:8px;right:8px;z-index:20;padding:3px 11px;border:0;border-radius:999px;background:#1b2a3f;color:#fff;font-size:max(9pt,calc(11pt*var(--k,1)));font-weight:700;cursor:default;box-shadow:0 2px 8px #0003}.dens.warn{background:var(--red)}body.editing .dens{display:block}
@media print{.dens{display:none!important}}
.logo{display:block;flex:none;align-self:flex-start;width:auto;max-width:100%;object-fit:contain}.cover-top{align-items:center}.cover-top .logo{height:12mm}.cover-bottom .logo,.thanks-bottom .logo{height:12mm}.cover-bottom .logo{align-self:flex-end}
body:has(.agenda-page) .cover-route{display:none}.cover:not(.simple):not(.stripe):not(:has(.cover-route:not([hidden]))) .cover-bottom,body:has(.agenda-page) .cover:not(.simple):not(.stripe) .cover-bottom{margin-top:auto;padding-top:6mm;border-top:2px solid var(--blue)}
.cover:not(.simple):not(.stripe):not(:has(.cover-route:not([hidden]))) .cover-label,body:has(.agenda-page) .cover:not(.simple):not(.stripe) .cover-label{margin-top:auto}
.cs-logo{height:30mm;margin-bottom:10mm}.cs-plate{align-self:stretch;margin-bottom:10mm;padding:7mm 6mm;background:#fff;border-radius:6px}.cs-plate .logo{height:26mm;margin:0 auto}
/* 발표 효과(선택): 순차 등장 · 숫자 올라가기 · 호버 강조 · 타이머 쪽 · 참여형 계산기 */
body.present [data-step]{transition:opacity .4s ease-out,transform .4s ease-out}body.present [data-step]:not(.is-on){opacity:0;transform:translateY(14px)}
body:not(.editing) .hover-focus>*{transition:opacity .25s,transform .25s}body:not(.editing) .hover-focus:has(>*:hover)>*:not(:hover){opacity:.38}body:not(.editing) .hover-focus>*:hover{transform:translateY(-3px)}
.timer-page{border-top:0;justify-content:center;align-items:center;text-align:center}.timer{display:flex;flex-direction:column;align-items:center}
.timer-label{font-size:max(9pt,calc(22pt*var(--k,1)));font-weight:700;color:var(--slate)}.timer-digits{margin:10px 0 4px;font-size:max(9pt,calc(150pt*var(--k,1)));font-weight:800;line-height:1;letter-spacing:-4px;color:var(--blue);font-variant-numeric:tabular-nums}.timer-digits span{display:inline-block}.timer-digits .tk{animation:tk .45s ease-out}
@keyframes tk{from{filter:blur(6px);opacity:.3}to{filter:none;opacity:1}}.timer.done .timer-digits{color:var(--red-ink)}.timer-sub{margin-top:14px;font-size:max(9pt,calc(17pt*var(--k,1)));color:var(--muted)}
.timer-ctl{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:22px}.timer-ctl button,.timer-in{height:42px;padding:0 16px;border:1.5px solid var(--line-card);border-radius:8px;background:#fff;color:var(--ink);font:inherit;font-size:max(9pt,calc(14pt*var(--k,1)));cursor:pointer}.timer-ctl button.go{background:var(--blue);border-color:var(--blue);color:#fff;font-weight:700}.timer-in{width:210px;cursor:text}
.sim{padding:20px 24px;border:1.5px solid var(--line-card);border-radius:8px;background:rgba(255,255,255,.94)}.sim label{display:block;font-size:max(9pt,calc(16pt*var(--k,1)));font-weight:700}.sim label output{color:var(--blue)}.sim input[type=range]{width:100%;margin:12px 0 14px;accent-color:var(--blue)}
.sim-result{display:flex;align-items:baseline;gap:10px;margin-bottom:12px}.sim-result strong{font-size:max(9pt,calc(44pt*var(--k,1)));font-weight:800;line-height:1;color:var(--blue)}.sim-result span{font-size:max(9pt,calc(15pt*var(--k,1)));color:var(--muted)}
.sim-grid{display:grid;grid-template-columns:repeat(var(--cols,25),1fr);gap:3px}.sim-grid i{display:block;aspect-ratio:1;border-radius:2px;background:var(--line)}.sim-grid i.on{background:var(--blue)}
@media (prefers-reduced-motion:reduce){body.present [data-step]{transition:none;transform:none!important}.timer-digits .tk{animation:none}}
@media print{[data-step]{opacity:1!important;transform:none!important}.timer-ctl,.timer-in{display:none!important}.hover-focus>*{opacity:1!important;transform:none!important}}
/* 밀도와 글자 크기: 쪽의 data-density(또는 #deck의 data-density)로 본문 글자 배율(--k)을 정한다. 머리글·바닥글은 쪽마다 같게 둔다.
 1 여유(크게·적게) 1.15 · 2 표준 1 · 3 상세 .88 · 4 밀집(작게·많이) .78. 제목(h2)은 덜 줄이고 덜 키운다. 9pt 아래로는 줄이지 않는다.
 세밀하게 바꿀 때는 쪽이나 #deck에 style="--k:1.05"처럼 직접 준다. */
:is(.sheet[data-density="1"],#deck[data-density="1"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page)){--k:1.15}
:is(.sheet[data-density="3"],#deck[data-density="3"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page)){--k:.88}
:is(.sheet[data-density="4"],#deck[data-density="4"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page)){--k:.78}
:is(.sheet[data-density="1"],#deck[data-density="1"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page))>h2{--k:1.1}
:is(.sheet[data-density="3"],#deck[data-density="3"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page))>h2{--k:.9}
:is(.sheet[data-density="4"],#deck[data-density="4"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page))>h2{--k:.82}
:is(.sheet[data-density="4"],#deck[data-density="4"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page))>h2{margin:2.5mm 0 4mm}
:is(.sheet[data-density="1"],#deck[data-density="1"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page)) td{padding-top:13px;padding-bottom:13px}
:is(.sheet[data-density="4"],#deck[data-density="4"] .sheet:not([data-density]):not(.cover):not(.thanks):not(.divider):not(.agenda-page)) td{padding-top:5px;padding-bottom:5px}
:is(.cover,.thanks,.divider,.agenda-page),.sheet>header,.sheet>footer,.dens{--k:1}
/* 표지 장면(선택): .cover[data-scene="sea|rise|geo"] — 상징 하나를 담은 배경 그림 + 느린 움직임 하나. 그림은 JS가 넣는다(sceneInit). 감사 쪽에 같은 장면을 쓰면 멈춘 채로 보인다 */
.cover[data-scene],.thanks[data-scene]{background:#fff}.sheet>.scene-bg{position:absolute;inset:0;z-index:0;width:100%;height:100%;pointer-events:none}
.cover[data-scene] .cover-top span{color:var(--slate)}
.cover[data-scene="sea"] .cover-bottom,.thanks[data-scene="sea"] .thanks-bottom{color:#fff;border-top-color:rgba(255,255,255,.35)}.cover[data-scene="sea"] .cover-bottom .who b{color:#fff}
.scene-bg .sc-wave{animation:scWave 26s linear infinite}.scene-bg .sc-wave2{animation:scWave 38s linear infinite reverse}.scene-bg .sc-glow{transform-box:fill-box;transform-origin:center;animation:scGlow 7s ease-in-out infinite alternate}
.scene-bg .sc-drift{animation:scWave2 70s linear infinite}@keyframes scWave2{to{transform:translateX(-1600px)}}.divider[data-scene]{background:#fff}.divider[data-scene] .div-num{position:relative;z-index:1}
.scene-bg .sc-spin{transform-box:view-box;transform-origin:var(--sc-o,1240px 450px);animation:scSpin 90s linear infinite}.scene-bg .sc-pulse{transform-box:fill-box;transform-origin:center;animation:scGlow 4s ease-in-out infinite alternate}
@keyframes scWave{to{transform:translateX(-400px)}}@keyframes scGlow{from{transform:scale(1);opacity:.14}to{transform:scale(1.12);opacity:.3}}@keyframes scSpin{to{transform:rotate(360deg)}}
.thanks .scene-bg *,body.editing .scene-bg *{animation:none!important}
@media (prefers-reduced-motion:reduce){.scene-bg *{animation:none!important}}@media print{.scene-bg *{animation:none!important}}
/* 포인트 색(--accent): 테마마다 하나. 장식·짧은 라벨에만 쓴다(상태 표시의 빨강, 차트, 긴 글에는 쓰지 않음) */
.section-number{box-shadow:inset 0 -4px 0 var(--accent)}
.cover .cover-label::before{content:"";display:block;width:16mm;height:4px;margin-bottom:5mm;background:var(--accent)}
thead th{box-shadow:inset 0 -4px 0 var(--accent)}.metric:not(.primary):not(.forecast)>span,.fact>span{color:var(--accent-ink);font-weight:700}
/* 진행 막대·현재 위치·간지 쪽 목록·자체 검수 */
#prog{position:fixed;left:0;right:0;bottom:0;z-index:8;display:flex;gap:3px;height:9px;padding:0 4px 4px}#prog a{display:block;min-width:4px;border-radius:3px;background:#c4ced980;overflow:hidden;cursor:pointer}#prog a.cur{background:#c4ced9}#prog i{display:block;height:100%;width:0;background:var(--blue);border-radius:3px;transition:width .3s}#prog a.cur i{background:var(--accent)}
body.present #prog{opacity:.55}body.present #prog:hover{opacity:1}
#crumb{position:absolute;left:14px;top:50%;transform:translateY(-50%);max-width:calc(50% - 330px);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px;color:var(--muted)}#crumb b{color:var(--blue)}@media(max-width:1280px){#crumb{display:none}}
.div-list{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:0 9mm;margin:7mm 0 0;padding:0;font-size:max(9pt,calc(14pt*var(--k,1)))}.div-list a{display:flex;gap:3.5mm;padding:2.6mm 0;border-bottom:1px solid var(--line);color:var(--ink)}.div-list a:hover{color:var(--blue)}.div-list b{flex:none;font-weight:800;color:var(--accent-ink);font-variant-numeric:tabular-nums}.div-list span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sheet.ck-bad{outline:4px solid var(--red);outline-offset:2px}#ckp{position:fixed;top:64px;right:14px;z-index:60;width:340px;max-height:70vh;overflow:auto;padding:12px 14px;border-radius:12px;background:#fff;box-shadow:0 10px 34px #0f1f3a33;font-size:14.5px;line-height:1.45}#ckp>b{display:block;margin:0 22px 8px 0;font-size:16.5px}#ckp .ckx{position:absolute;top:8px;right:8px;border:0;background:none;font-size:17px;cursor:pointer;color:var(--muted)}#ckp a{display:block;padding:7px 0;border-top:1px solid var(--line);cursor:pointer;color:var(--ink)}#ckp em{display:block;font-style:normal;font-weight:800;color:var(--red-ink)}
@media print{#prog,#crumb,#ckp{display:none!important}.sheet.ck-bad{outline:0}}
/* 차트(Chart.js, 선택) */
.cjs{position:relative;margin:0;width:100%;min-width:0;height:300px;overflow:hidden}.split>*,.two-cols>*,.three-cols>*{min-width:0}.cjs canvas{display:block}.cjs:has(.cjs-fb){height:auto!important}.cjs table.cjs-fb{font-size:max(9pt,calc(13pt*var(--k,1)))}.cjs p.cjs-fb{margin-top:8px}
/* QR 코드·ECharts(선택) */
.qr{margin:0;display:flex;flex-direction:column;align-items:center;gap:8px;width:150px}.qr svg.qr-svg{display:block;width:100%;height:auto}.qr figcaption{font-size:max(9pt,calc(12pt*var(--k,1)));font-weight:700;color:var(--ink);text-align:center;line-height:1.35}.qr .qr-fb{margin:0;width:100%;padding:10px;border:2px dashed var(--line-card);border-radius:8px;font-size:max(9pt,calc(11pt*var(--k,1)));color:var(--ink);word-break:break-all;text-align:center}
.qr-panel{display:flex;align-items:center;gap:22px;padding:14px 22px 14px 14px;border:1px solid var(--line-card);border-radius:8px;background:#fff}.qr-panel .qr{width:128px;flex:none}.qr-panel b{display:block;font-size:max(9pt,calc(17pt*var(--k,1)));color:var(--blue)}.qr-panel span{display:block;margin-top:4px;font-size:max(9pt,calc(14pt*var(--k,1)));color:var(--ink)}.qr-panel small{display:block;margin-top:6px;font-size:max(9pt,calc(11pt*var(--k,1)));color:var(--muted);word-break:break-all}.thanks-main .qr-panel{align-self:flex-start;margin-top:26px}
.ec{position:relative;margin:0;width:100%;height:300px}.ec>.ec-c{position:absolute;inset:0}.ec:has(.cjs-fb){height:auto!important}.ec table.cjs-fb{font-size:max(9pt,calc(13pt*var(--k,1)))}.ec p.cjs-fb{margin-top:8px}
/* 무료 웹폰트(쓸 때만 내려받음): SUIT·G마켓 산스·페이퍼로지. 프리텐다드는 <head>의 링크, 본고딕·명조·IBM Plex는 Google Fonts 링크 */
@font-face{font-family:'SUIT Variable';src:url(https://cdn.jsdelivr.net/gh/sun-typeface/SUIT@2/fonts/variable/woff2/SUIT-Variable.woff2) format('woff2-variations');font-weight:100 900;font-display:swap}
@font-face{font-family:GmarketSans;src:url(https://cdn.jsdelivr.net/gh/projectnoonnu/noonfonts_2001@1.1/GmarketSansMedium.woff) format('woff');font-weight:500;font-display:swap}@font-face{font-family:GmarketSans;src:url(https://cdn.jsdelivr.net/gh/projectnoonnu/noonfonts_2001@1.1/GmarketSansBold.woff) format('woff');font-weight:700 900;font-display:swap}
@font-face{font-family:Paperlogy;src:url(https://cdn.jsdelivr.net/gh/projectnoonnu/2408-3@1.0/Paperlogy-4Regular.woff2) format('woff2');font-weight:400;font-display:swap}@font-face{font-family:Paperlogy;src:url(https://cdn.jsdelivr.net/gh/projectnoonnu/2408-3@1.0/Paperlogy-7Bold.woff2) format('woff2');font-weight:700;font-display:swap}@font-face{font-family:Paperlogy;src:url(https://cdn.jsdelivr.net/gh/projectnoonnu/2408-3@1.0/Paperlogy-8ExtraBold.woff2) format('woff2');font-weight:800 900;font-display:swap}
/* 타이포그래피 강도: <body data-type="calm|bold">(시안은 section.variant). 없으면 표준 */
h2 em{font-style:normal;color:var(--blue)}
[data-type=calm] h2{font-size:max(9pt,calc(24pt*var(--k,1)));font-weight:700;letter-spacing:-.3px}[data-type=calm] h2 em{color:inherit}[data-type=calm] .cover h1{font-size:max(9pt,calc(36pt*var(--k,1)));letter-spacing:-.6px}[data-type=calm] .cover.simple h1{font-size:max(9pt,calc(40pt*var(--k,1)))}[data-type=calm] .statement blockquote{font-size:max(9pt,calc(27pt*var(--k,1)))}[data-type=calm] .thanks-main h2{font-size:max(9pt,calc(52pt*var(--k,1)))}
[data-type=bold] h2{font-size:max(9pt,calc(31pt*var(--k,1)));line-height:1.18;letter-spacing:-1.2px}[data-type=bold] .cover h1{font-size:max(9pt,calc(52pt*var(--k,1)));line-height:1.18;letter-spacing:-2px}[data-type=bold] .cover.simple h1{font-size:max(9pt,calc(58pt*var(--k,1)))}[data-type=bold] .cover-sub{font-size:max(9pt,calc(26pt*var(--k,1)))}
[data-type=bold] .statement blockquote{font-size:max(9pt,calc(38pt*var(--k,1)));line-height:1.35;letter-spacing:-1.2px}[data-type=bold] .metric strong{font-size:max(9pt,calc(54pt*var(--k,1)));letter-spacing:-2px}[data-type=bold] .summary-key strong{font-size:max(9pt,calc(29pt*var(--k,1)));letter-spacing:-.6px}[data-type=bold] .divider h2{font-size:max(9pt,calc(48pt*var(--k,1)))}[data-type=bold] .div-num{font-size:max(9pt,calc(130pt*var(--k,1)))}[data-type=bold] .thanks-main h2{font-size:max(9pt,calc(76pt*var(--k,1)));letter-spacing:-3px}[data-type=bold] .kw{color:var(--accent-ink);font-weight:800}
/* 연출 효과(선택): #deck data-fx="enter bars photo" · 배경 영상 · 상세 보기(쪽 안) · 유리 패널 */
@keyframes slideIn{from{opacity:0;transform:translateY(22px)}to{opacity:1;transform:none}}@keyframes barFillX{from{transform:scaleX(0)}to{transform:none}}@keyframes barFillY{from{transform:scaleY(0)}to{transform:none}}@keyframes photoReveal{from{filter:blur(3px);opacity:.35}to{filter:none;opacity:1}}
body.present #deck[data-fx~=enter] .sheet-wrap.fx-in :is(h2,main>*,.cover h1,.cover-label,.cover-sub,.thanks-main>*,.div-body>*):not([data-step]):not([data-anim]){animation:slideIn .65s cubic-bezier(.16,1,.3,1) both;animation-delay:calc(var(--fi,0)*90ms)}
body.present #deck[data-fx~=bars] .sheet-wrap.fx-in :is(.bar span,.bar i){transform-origin:left;animation:barFillX .9s cubic-bezier(.16,1,.3,1) .25s both}body.present #deck[data-fx~=bars] .sheet-wrap.fx-in :is(.colchart i,.funnel .bx i){transform-origin:bottom;animation:barFillY .9s cubic-bezier(.16,1,.3,1) .25s both}
body.present #deck[data-fx~=photo] .sheet-wrap.fx-in :is(.tour img,main figure:not(.cjs) img){animation:photoReveal 1.1s ease-out .15s both}
.sheet>video.bg-video{position:absolute;inset:0;z-index:0;width:100%;height:100%;object-fit:cover;pointer-events:none}.sheet.has-video::after{content:"";position:absolute;inset:0;z-index:0;background:linear-gradient(90deg,rgba(255,255,255,.94) 0%,rgba(255,255,255,.8) 48%,rgba(255,255,255,.2) 100%);pointer-events:none}
.glass{padding:18px 22px;border:1px solid rgba(255,255,255,.7);border-radius:10px;background:rgba(255,255,255,.6);-webkit-backdrop-filter:blur(10px) saturate(1.2);backdrop-filter:blur(10px) saturate(1.2)}
.more{display:inline-flex;align-items:center;gap:6px;height:36px;margin-top:12px;padding:0 14px;border:1.5px solid var(--blue);border-radius:8px;background:#fff;color:var(--blue);font:inherit;font-size:max(9pt,calc(13pt*var(--k,1)));font-weight:700;cursor:pointer}.more::after{content:"›";font-size:max(9pt,calc(16pt*var(--k,1)));line-height:1}
@keyframes detailFade{from{opacity:0}to{opacity:1}}@keyframes detailIn{from{opacity:0;transform:translateY(18px) scale(.985)}to{opacity:1;transform:none}}
/* 상세 보기: 쪽 안에서 겹쳐 열린다(발표 화면 비율·글꼴 그대로). 쪽 바깥(옆 패널)으로 나가지 않는다 */
.sheet>dialog.drawer{position:absolute;inset:0;z-index:30;width:auto;height:auto;max-width:none;max-height:none;margin:0;padding:22mm 18mm 16mm;border:0;background:rgba(244,247,251,.82);-webkit-backdrop-filter:blur(3px);backdrop-filter:blur(3px);color:var(--ink);font-family:var(--font);font-size:max(9pt,calc(14pt*var(--k,1)));cursor:default}.sheet>dialog.drawer[open]{display:flex;flex-direction:column;justify-content:center;animation:detailFade .25s ease-out both}
.sheet>dialog.drawer>.drawer-head,.sheet>dialog.drawer>.drawer-body{background:#fff;box-shadow:0 18px 50px #0f1f3a2e;animation:detailIn .38s cubic-bezier(.16,1,.3,1) both}
.drawer-head{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:16px 24px;border:1.5px solid var(--line-card);border-bottom:0;border-top:4px solid var(--blue);border-radius:10px 10px 0 0}.drawer-head b{font-size:max(9pt,calc(19pt*var(--k,1)));font-weight:800;color:var(--blue)}.drawer-x{height:36px;padding:0 14px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--muted);font:inherit;font-size:max(9pt,calc(12.5pt*var(--k,1)));cursor:pointer}.drawer-x:hover{background:var(--pale)}.drawer-body{min-height:0;max-height:100%;overflow:auto;padding:18px 24px 22px;border:1.5px solid var(--line-card);border-top:1px solid var(--line);border-radius:0 0 10px 10px;line-height:1.6}.drawer-body table{font-size:max(9pt,calc(13.5pt*var(--k,1)))}
body.present #deck{touch-action:none}
@media (prefers-reduced-motion:reduce){body.present #deck .sheet-wrap.fx-in *{animation:none!important}dialog.drawer[open],dialog.drawer>*{animation:none!important}}
@media print{.bg-video,.more,dialog.drawer{display:none!important}.glass{background:#fff;-webkit-backdrop-filter:none;backdrop-filter:none}}
.nojs{position:sticky;top:0;z-index:20;padding:10px 16px;border-bottom:1px solid #f0d68a;background:#fff3cd;color:#5c4400;font-size:max(9pt,calc(12.5pt*var(--k,1)));line-height:1.5;text-align:center}.js .nojs{display:none}
@media print{.nojs,#szp{display:none!important}}
/* 목차 패널(쪽 이동): 섹션 머리 → 쪽, 현재 쪽 강조, 긴 제목 말줄임 */
#outline{width:min(400px,92vw);padding:0;font-size:max(9pt,calc(12.5pt*var(--k,1)));overscroll-behavior:contain}
#outline .ol-head{position:sticky;top:0;z-index:1;display:flex;align-items:center;gap:10px;padding:16px 18px 14px;background:#fff;border-bottom:1px solid var(--line)}#outline .ol-head b{font-size:max(9pt,calc(16pt*var(--k,1)));font-weight:800}
#outline .ol-pos{padding:3px 10px;border-radius:999px;background:var(--pale);color:var(--blue);font-size:max(9pt,calc(11pt*var(--k,1)));font-weight:700;font-variant-numeric:tabular-nums}#outline .ol-x{margin-left:auto;height:32px;padding:0 12px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--muted);font:inherit;font-size:max(9pt,calc(11.5pt*var(--k,1)));cursor:pointer}#outline .ol-x:hover{background:var(--pale)}
#outline .ol-list{display:flex;flex-direction:column;padding:8px 0 28px}
#outline button.ol-item,#outline button.ol-sh{display:flex;align-items:center;width:100%;margin:0;border:0;background:transparent;color:inherit;font:inherit;text-align:left;cursor:pointer}
#outline .ol-item{gap:10px;min-height:38px;padding:6px 18px}#outline .ol-item:hover,#outline .ol-sh:hover{background:#f3f7fc}#outline .ol-item:focus-visible,#outline .ol-sh:focus-visible{outline:2px solid var(--blue);outline-offset:-2px}
#outline .ol-no{flex:none;width:26px;color:#8a9bb0;font-size:max(9pt,calc(11pt*var(--k,1)));font-weight:700;text-align:right;font-variant-numeric:tabular-nums}
#outline .ol-t{flex:1;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;line-height:1.4}
#outline .ol-solo{color:var(--muted)}#outline .ol-tag{flex:none;padding:1px 7px;border:1px solid var(--line);border-radius:5px;color:var(--slate);font-size:max(9pt,calc(10pt*var(--k,1)));font-style:normal;font-weight:700}
#outline .ol-sec{margin-top:6px}#outline .ol-sh{gap:10px;padding:10px 18px 6px}#outline .ol-badge{flex:none;min-width:30px;padding:2px 6px;border-radius:5px;background:var(--blue);color:#fff;font-size:max(9pt,calc(11pt*var(--k,1)));font-weight:800;text-align:center}
#outline .ol-name{flex:1;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:max(9pt,calc(13.5pt*var(--k,1)));font-weight:800;color:var(--ink)}#outline .ol-range{flex:none;color:#8a9bb0;font-size:max(9pt,calc(10.5pt*var(--k,1)));font-style:normal;font-weight:700}
#outline .ol-page{position:relative;padding-left:44px}#outline .ol-page::before{content:"";position:absolute;left:32px;top:0;bottom:0;width:2px;background:var(--line)}
#outline .ol-item.cur{background:var(--pale);color:var(--blue);font-weight:700}#outline .ol-item.cur .ol-no{color:var(--blue)}#outline .ol-page.cur::before{left:31px;width:4px;border-radius:2px;background:var(--blue)}#outline .ol-solo.cur{box-shadow:inset 4px 0 0 var(--blue)}
#outline .ol-sec.cur-sec .ol-name{color:var(--blue)}#outline .ol-sec:not(.cur-sec) .ol-badge{background:var(--slate)}
/* 화면 전환 효과 */
body.present .sheet-wrap.tp-next{animation:tpNext .34s cubic-bezier(.2,.7,.2,1) both}body.present .sheet-wrap.tp-prev{animation:tpPrev .34s cubic-bezier(.2,.7,.2,1) both}body.present .sheet-wrap.tp-fade{animation:tpFade .3s ease-out both}
@keyframes tpNext{from{opacity:0;transform:translateX(3%)}to{opacity:1;transform:none}}@keyframes tpPrev{from{opacity:0;transform:translateX(-3%)}to{opacity:1;transform:none}}@keyframes tpFade{from{opacity:0}to{opacity:1}}
@media (prefers-reduced-motion:reduce){body.present .sheet-wrap.tp-next,body.present .sheet-wrap.tp-prev,body.present .sheet-wrap.tp-fade,body.present .sheet-wrap.tp-zoom,body.present .sheet-wrap.tp-up,body.present .sheet-wrap.tp-wipe{animation:none}}
/* 개체 효과(data-anim)·쪽 전환(쪽마다 data-transition) — 사용자가 편집 모드에서 지정 */
@keyframes aFade{from{opacity:0}to{opacity:1}}@keyframes aUp{from{opacity:0;transform:translateY(28px)}to{opacity:1;transform:none}}@keyframes aLeft{from{opacity:0;transform:translateX(-44px)}to{opacity:1;transform:none}}@keyframes aRight{from{opacity:0;transform:translateX(44px)}to{opacity:1;transform:none}}
@keyframes aZoom{from{opacity:0;transform:scale(.85)}to{opacity:1;transform:none}}@keyframes aBlur{from{opacity:0;filter:blur(8px)}to{opacity:1;filter:none}}@keyframes aWipe{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}@keyframes aPulse{0%,100%{transform:none}45%{transform:scale(1.07)}}
[data-anim=fade]{--an:aFade}[data-anim=up]{--an:aUp}[data-anim=left]{--an:aLeft}[data-anim=right]{--an:aRight}[data-anim=zoom]{--an:aZoom}[data-anim=blur]{--an:aBlur}[data-anim=wipe]{--an:aWipe}[data-anim=pulse]{--an:aPulse}
body.present .sheet-wrap.active [data-anim].a-run,[data-anim].a-prev{animation-name:var(--an);animation-timing-function:cubic-bezier(.16,1,.3,1);animation-fill-mode:both}body.present [data-step][data-anim]{transition:none}
@keyframes tpZoom{from{opacity:0;transform:scale(.94)}to{opacity:1;transform:none}}@keyframes tpUp{from{opacity:0;transform:translateY(6%)}to{opacity:1;transform:none}}@keyframes tpWipe{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
body.present .sheet-wrap.tp-zoom{animation:tpZoom .45s cubic-bezier(.16,1,.3,1) both}body.present .sheet-wrap.tp-up{animation:tpUp .45s cubic-bezier(.16,1,.3,1) both}body.present .sheet-wrap.tp-wipe{animation:tpWipe .55s cubic-bezier(.65,0,.35,1) both}
body.editing .sheet [data-anim],body.editing .sheet [data-step]{outline:1px dashed #8fb0d3;outline-offset:3px}
.edit-bar{flex-wrap:wrap;justify-content:center}.edit-bar select{height:34px;max-width:118px;padding:0 6px;border:1px solid #e3e9f0;border-radius:9px;background:#fff;color:#2b3a4f;font:inherit;font-size:max(9pt,calc(11.5pt*var(--k,1)));cursor:pointer}.edit-bar select:disabled{opacity:.45;cursor:default}
@media (prefers-reduced-motion:reduce){body.present [data-anim].a-run,[data-anim].a-prev{animation:none!important}}
@media print{[data-anim]{animation:none!important;opacity:1!important;transform:none!important;filter:none!important;clip-path:none!important}}
```

### JS (`assets/deck.js`와 같음 — 코드 실행이 안 될 때만 옮겨 적는다)

```js
document.documentElement.classList.add('js');const wraps=[...document.querySelectorAll('.sheet-wrap')],$=id=>document.getElementById(id);let current=0,presenting=false,editing=false,typing=null,sel=null,drag=null,box=null;const undoStack=[];let dirty=false;const markDirty=v=>{dirty=v;const s=document.getElementById('save');if(s){s.classList.toggle('dirty',v);s.title=v?'저장하지 않은 변경 있음 · 편집본 저장 (Ctrl+S)':'편집본 저장 (Ctrl+S)'}};undoStack.push=function(...a){markDirty(true);return Array.prototype.push.apply(this,a)};
/* 쪽 크기는 늘 화면에 그려지는 숨은 측정 상자(#szp, 크기 = --sw × --sh)로 잰다. 발표 중에는 지금 쪽 말고는 모두 숨겨져(display:none) 크기가 0으로 재지므로, 쪽을 직접 재면 배율이 깨진다 */
let pageW=0,pageH=0;function pageSize(){let p=document.getElementById('szp');if(!p){p=document.createElement('div');p.id='szp';p.setAttribute('aria-hidden','true');p.style.cssText='position:absolute;left:-10000px;top:0;width:var(--sw);height:var(--sh);visibility:hidden;pointer-events:none';document.body.appendChild(p)}const w=p.offsetWidth,h=p.offsetHeight;if(w>0&&h>0){pageW=w;pageH=h}return[pageW,pageH]}
function fit(){const [W,H]=pageSize();if(!W||!H)return;const tb=document.querySelector('.toolbar'),tbh=tb?tb.offsetHeight:0,vp=document.getElementById('vp'),VW=vp&&vp.clientWidth||innerWidth,VH=vp&&vp.clientHeight||innerHeight,sc=presenting?Math.min(VW/W,VH/H):Math.min(1,Math.max(300,innerWidth-32)/W,Math.max(240,innerHeight-tbh-30)/H);if(!isFinite(sc)||sc<=0)return;document.documentElement.style.setProperty('--tbh',tbh+'px');for(const w of wraps){w.style.width=(W*sc)+'px';w.style.height=(H*sc)+'px';w.firstElementChild.style.transform='scale('+sc+')'}$('count').textContent=(current+1)+' / '+wraps.length;{const q=document.getElementById('pbcount');if(q)q.textContent=(current+1)+' / '+wraps.length}placeBox();redraw()}
function show(i,raw){document.querySelectorAll('dialog.drawer[open]').forEach(o=>o.close());const dd=i-current;if(presenting&&!raw&&(dd===1||dd===-1)&&stepGo(dd))return;const prev=current;current=Math.max(0,Math.min(wraps.length-1,i));wraps.forEach((w,j)=>w.classList.toggle('active',j===current));if(presenting&&prev!==current){animIn(wraps[current],Math.abs(current-prev)>1?0:current-prev);stepEnter(current,dd===-1&&!raw)}if(!presenting){navLock=Date.now()+900;wraps[current].scrollIntoView({behavior:'smooth',block:'start'})}try{history.replaceState(null,'','#p'+(current+1))}catch(_){}typeof fxSync==='function'&&editing&&fxSync();fit()}
$('prev').onclick=()=>show(current-1);$('next').onclick=()=>show(current+1);
$('print').onclick=()=>window.print();addEventListener('resize',fit);addEventListener('beforeprint',()=>{endTyping();sel=null;placeBox()});
/* 보기 화면의 현재 쪽 = 툴바 바로 아래에 가장 가까운 쪽(여러 쪽이 한 화면에 보여도 맨 위 쪽) */
let navLock=0;function syncCur(){if(presenting||Date.now()<navLock)return;const tb=(document.querySelector('.toolbar')||{}).offsetHeight||0;let b=0,bd=1e9;wraps.forEach((w,i)=>{const d=Math.abs(w.getBoundingClientRect().top-tb);if(d<bd){bd=d;b=i}});current=b;$('count').textContent=(current+1)+' / '+wraps.length}
const obs=new IntersectionObserver(syncCur,{threshold:[0,.5,1]});wraps.forEach(w=>obs.observe(w));addEventListener('scroll',()=>{clearTimeout(obs._t);obs._t=setTimeout(syncCur,120)},{passive:true});
/* ===== 편집 모드: 글 수정 · 이동 · 크기(글자 비례) ===== */
const scaleOf=s=>s.getBoundingClientRect().width/s.offsetWidth||1;
const hasText=n=>[...n.childNodes].some(c=>c.nodeType===3&&c.textContent.trim());
function pick(t,sheet){let el=t.nodeType===1?t:t.parentElement;while(el&&el!==sheet){if(el.tagName==='IMG'||el.classList.contains('tbox')||el.matches('figure.cjs,figure.ec,figure.qr')||hasText(el)){while(el.parentElement&&el.parentElement!==sheet&&getComputedStyle(el).display==='inline')el=el.parentElement;return el}el=el.parentElement}return null}
function mkBox(){box=document.createElement('div');box.className='edit-box';for(const h of['nw','ne','sw','se','w','e']){const i=document.createElement('i');i.dataset.h=h;box.appendChild(i)}}
function placeBox(){if(!box)mkBox();if(!sel||!editing||!sel.isConnected){box.remove();return}const s=sel.closest('.sheet'),sr=s.getBoundingClientRect(),r=sel.getBoundingClientRect(),k=sr.width/s.offsetWidth;if(box.parentElement!==s)s.appendChild(box);box.style.left=((r.left-sr.left)/k-s.clientLeft)+'px';box.style.top=((r.top-sr.top)/k-s.clientTop)+'px';box.style.width=(r.width/k)+'px';box.style.height=(r.height/k)+'px'}
const setT=(el,x,y)=>{el.dataset.tx=x;el.dataset.ty=y;el.style.transform='translate('+x+'px,'+y+'px)'};
const snap=el=>({el,tx:el.dataset.tx,ty:el.dataset.ty,st:[el,...el.querySelectorAll('*')].map(n=>[n,n.getAttribute('style')])});
function doUndo(){const u=undoStack.pop();if(!u)return;if(u.fn){u.fn();sel=null;placeBox();return}for(const[n,s]of u.st)s===null?n.removeAttribute('style'):n.setAttribute('style',s);u.tx===undefined?delete u.el.dataset.tx:u.el.dataset.tx=u.tx;u.ty===undefined?delete u.el.dataset.ty:u.el.dataset.ty=u.ty;placeBox()}
function scaleFonts(el,f){undoStack.push(snap(el));for(const n of[el,...el.querySelectorAll('*')])n.style.fontSize=(parseFloat(getComputedStyle(n).fontSize)*f)+'px';placeBox()}
function select(el){sel=el;placeBox();typeof fxSync==='function'&&fxSync()}
function startTyping(el,e){if(el.tagName==='IMG')return;endTyping();typing=el;el.contentEditable='true';box&&box.classList.add('typing');el.focus();if(e&&document.caretRangeFromPoint){const r=document.caretRangeFromPoint(e.clientX,e.clientY);if(r){const s=getSelection();s.removeAllRanges();s.addRange(r)}}}
function endTyping(){if(!typing)return;const t=typing;typing=null;t.removeAttribute('contenteditable');t.normalize();box&&box.classList.remove('typing');if(!t.textContent.trim()&&t.classList.contains('tbox')){t.remove();sel=null}placeBox()}
function setEditing(on){if(on)setTool('none',true);if(on&&presenting)setPresent(false);editing=on;document.body.classList.toggle('editing',on);$('edit').querySelector('span').textContent=on?'편집 종료':'편집';$('edit').classList.toggle('edit-on',on);if(!on){endTyping();sel=null}else try{document.execCommand('defaultParagraphSeparator',false,'br')}catch(_){}placeBox();if(on)densUpdate()}
$('edit').onclick=()=>setEditing(!editing);
$('addtext').onclick=()=>{const s=wraps[current].firstElementChild,d=document.createElement('div');d.className='tbox';d.textContent='새 텍스트';s.appendChild(d);select(d);startTyping(d);getSelection().selectAllChildren(d)};
$('fdown').onclick=()=>sel&&scaleFonts(sel,.9);$('fup').onclick=()=>sel&&scaleFonts(sel,1.1);$('undo').onclick=doUndo;
function cleanHtml(){endTyping();sel=null;placeBox();countReset();const c=document.documentElement.cloneNode(true);c.querySelectorAll('.is-on,.timer.done,.fx-in,.a-run,.a-prev').forEach(n=>n.classList.remove('is-on','done','fx-in','a-run','a-prev'));c.querySelectorAll('[data-anim]').forEach(n=>{n.style.removeProperty('animation-delay');n.style.removeProperty('animation-duration');if(!n.getAttribute('style'))n.removeAttribute('style')});c.querySelectorAll('[style*="--fi"]').forEach(n=>{n.style.removeProperty('--fi');if(!n.getAttribute('style'))n.removeAttribute('style')});c.querySelectorAll('dialog[open]').forEach(n=>n.removeAttribute('open'));c.querySelectorAll('.edit-box,.dens,.ink,#trail,#laser,#penbar,#keys,#outline,#blank,#vp,#szp,#fsnote,.cjs-fb,.qr-fb,.ec-c,#prog,#crumb,#ckp').forEach(n=>n.remove());c.querySelectorAll('.ck-bad').forEach(n=>n.classList.remove('ck-bad'));c.querySelector('body').className='';c.classList.remove('js');c.querySelectorAll('[contenteditable]').forEach(n=>n.removeAttribute('contenteditable'));c.querySelectorAll('.sheet').forEach(s=>s.style.removeProperty('transform'));c.querySelectorAll('.sheet-wrap').forEach(w=>{w.style.removeProperty('width');w.style.removeProperty('height');w.classList.remove('active')});return '<!doctype html>\n'+c.outerHTML}
function downloadHtml(name){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([cleanHtml()],{type:'text/html'}));a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),3000)}
function saveHtml(){markDirty(false);downloadHtml((document.title||'deck')+'-편집본.html')}
$('save').onclick=saveHtml;
document.addEventListener('pointerdown',e=>{if(!editing)return;const h=e.target.closest&&e.target.closest('.edit-box i');if(h&&sel){e.preventDefault();const s=sel.closest('.sheet'),k=scaleOf(s),r=sel.getBoundingClientRect();if(getComputedStyle(sel.parentElement).display.includes('flex'))sel.style.flex='none';drag={t:'rs',h:h.dataset.h,x:e.clientX,y:e.clientY,k,w0:r.width/k,h0:r.height/k,tx:+sel.dataset.tx||0,ty:+sel.dataset.ty||0,fonts:[sel,...sel.querySelectorAll('*')].map(n=>[n,parseFloat(getComputedStyle(n).fontSize)]),sn:snap(sel)};return}
const sheet=e.target.closest&&e.target.closest('.sheet');if(!sheet){if(!e.target.closest('.toolbar,.edit-bar')){endTyping();sel=null;placeBox()}return}
if(typing&&typing.contains(e.target))return;endTyping();const el=pick(e.target,sheet);if(!el){sel=null;placeBox();return}e.preventDefault();select(el);drag={t:'mv',x:e.clientX,y:e.clientY,k:scaleOf(sheet),tx:+el.dataset.tx||0,ty:+el.dataset.ty||0,sn:snap(el)}},true);
document.addEventListener('pointermove',e=>{if(!drag||!sel)return;const dx=(e.clientX-drag.x)/drag.k,dy=(e.clientY-drag.y)/drag.k;if(!drag.pushed&&(Math.abs(dx)>1||Math.abs(dy)>1)){undoStack.push(drag.sn);drag.pushed=1}
if(drag.t==='mv')setT(sel,drag.tx+dx,drag.ty+dy);else{const L=drag.h.includes('w'),nw=Math.max(24,drag.w0+(L?-dx:dx));sel.style.width=nw+'px';if(L)setT(sel,drag.tx+(drag.w0-nw),drag.ty);if(sel.tagName==='IMG')sel.style.height=(drag.h0*nw/drag.w0)+'px';else if(drag.h.length===2){const f=nw/drag.w0;for(const[n,fs]of drag.fonts)n.style.fontSize=(fs*f)+'px'}}placeBox()});
document.addEventListener('pointerup',()=>{drag=null});
document.addEventListener('dblclick',e=>{if(!editing)return;const sheet=e.target.closest&&e.target.closest('.sheet');if(!sheet)return;const el=pick(e.target,sheet);if(el){select(el);startTyping(el,e)}});
document.addEventListener('focusout',e=>{if(typing&&e.target===typing)endTyping()});document.addEventListener('input',()=>placeBox());
addEventListener('keydown',e=>{if(!editing||/^(SELECT|OPTION)$/.test(e.target.tagName))return;const k=e.key,mod=e.ctrlKey||e.metaKey,stop=()=>{e.preventDefault();e.stopImmediatePropagation()};
if(mod&&k.toLowerCase()==='s'){stop();saveHtml();return}if(k==='Escape'){stop();if(typing)endTyping();else if(sel){sel=null;placeBox()}else setEditing(false);return}if(typing)return;
if(mod&&k.toLowerCase()==='z'){stop();doUndo();return}if(mod&&k.toLowerCase()==='v'&&clip){stop();pasteClip();return}if(!sel)return;if(mod&&k.toLowerCase()==='c'){stop();copySel();return}if(mod&&k.toLowerCase()==='d'){stop();dupSel();return}const st=e.shiftKey?10:1,M={ArrowLeft:[-st,0],ArrowRight:[st,0],ArrowUp:[0,-st],ArrowDown:[0,st]};
if(M[k]){stop();undoStack.push(snap(sel));setT(sel,(+sel.dataset.tx||0)+M[k][0],(+sel.dataset.ty||0)+M[k][1]);placeBox();return}
if(k==='Delete'||k==='Backspace'){stop();delSel();return}if(k==='Enter'){stop();startTyping(sel)}},true);
/* --- 기본 편집 · 개체 복사/삭제 --- */
let clip=null,clipSrc=null;
const cloneOf=el=>{const c=el.cloneNode(true);c.removeAttribute('contenteditable');c.querySelectorAll('[contenteditable]').forEach(n=>n.removeAttribute('contenteditable'));return c};
function delSel(){if(!sel||sel===typing)return;const el=sel,p=el.parentNode,nx=el.nextSibling;p.removeChild(el);undoStack.push({fn:()=>p.insertBefore(el,nx)});sel=null;placeBox()}
function copySel(){if(!sel)return;clip=cloneOf(sel);clipSrc=sel}
function dupSel(){if(!sel)return;const c=cloneOf(sel);setT(c,(+sel.dataset.tx||0)+16,(+sel.dataset.ty||0)+16);sel.after(c);undoStack.push({fn:()=>c.remove()});select(c)}
function pasteClip(){if(!clip)return;const s=wraps[current].firstElementChild,c=cloneOf(clip);setT(c,(+clip.dataset.tx||0)+16,(+clip.dataset.ty||0)+16);clip.dataset.tx=(+clip.dataset.tx||0)+16;clip.dataset.ty=(+clip.dataset.ty||0)+16;if(clipSrc&&clipSrc.isConnected&&s.contains(clipSrc))clipSrc.after(c);else(s.querySelector('main')||s).appendChild(c);undoStack.push({fn:()=>c.remove()});select(c)}
function upSel(){const p=sel&&sel.parentElement;if(p&&!p.classList.contains('sheet')&&p.tagName!=='MAIN')select(p)}
const range=()=>{const s=getSelection();return typing&&s.rangeCount&&!s.isCollapsed};
function styleAll(prop,val){if(!sel)return;undoStack.push(snap(sel));for(const n of[sel,...sel.querySelectorAll('*')])n.style[prop]=val;placeBox()}
function toggle(cmd,prop,on,off){if(range()){document.execCommand(cmd);return}if(!sel)return;styleAll(prop,(prop==='fontWeight'?parseInt(getComputedStyle(sel).fontWeight)>=700:prop==='fontStyle'?getComputedStyle(sel).fontStyle==='italic':getComputedStyle(sel).textDecorationLine.includes('underline'))?off:on)}
$('bold').onclick=()=>toggle('bold','fontWeight','800','400');$('ital').onclick=()=>toggle('italic','fontStyle','italic','normal');$('und').onclick=()=>toggle('underline','textDecoration','underline','none');
$('color').oninput=e=>styleAll('color',e.target.value);
$('aL').onclick=()=>sel&&(undoStack.push(snap(sel)),sel.style.textAlign='left');$('aC').onclick=()=>sel&&(undoStack.push(snap(sel)),sel.style.textAlign='center');$('aR').onclick=()=>sel&&(undoStack.push(snap(sel)),sel.style.textAlign='right');
$('up').onclick=upSel;$('dup').onclick=dupSel;$('del').onclick=delSel;
$('editbar').addEventListener('mousedown',e=>{if(!/^(INPUT|SELECT|OPTION)$/.test(e.target.tagName))e.preventDefault()});
$('help').onclick=()=>$('editbar').classList.toggle('help-on');
/* ===== 보기·발표 조작: 도구 · 쪽 넘김 · Esc를 한곳에서 관리 =====
 도구는 한 번에 하나: 없음 / 레이저 포인터(L, 발표 중) / 펜(P, 보기·발표).
 쪽 넘김 — 키보드는 언제나 같다(← → PageUp/Down, 발표 중 Space·↑·↓, 숫자+Enter, Home/End, [ ], G 목차).
   마우스는 도구에 따라: 도구 없음 = 클릭(왼쪽 1/3 이전)·휠·드래그 / 포인터 = 더블클릭만(누른 채 움직이면 잔상 궤적) / 펜 = 필기 전용(펜 막대 ◀ ▶ 사용).
 Esc — 도움말·목차 닫기 → 도구 끄기 → 발표 종료, 한 번에 한 단계. 전체 화면에서는 Esc 키 잠금으로 브라우저가 먼저 가로채지 않게 한다. */
const BC=document.body.classList,inUI=t=>t.closest&&t.closest('.toolbar,#outline,#keys,#penbar,.edit-bar,#blank,.timer,.sim,dialog,.more');
let tool='none',toolOff=0,refs=false;
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('.toolbar button');if(b)b.blur()});
const hint0=$('toast').innerHTML;let nb='',nt,ft;
function flash(m,ms){const k=$('toast');k.textContent=m;k.classList.add('on');clearTimeout(ft);ft=setTimeout(()=>{k.classList.remove('on');setTimeout(()=>k.innerHTML=hint0,350)},ms||1400)}
let barT;const bar=document.querySelector('.toolbar'),barShow=ms=>{bar.classList.add('show');clearTimeout(barT);barT=setTimeout(()=>bar.classList.remove('show'),ms)};
addEventListener('mousemove',e=>{if(!presenting)return;if(e.clientY<48)barShow(1500);else if(!bar.matches(':hover'))clearTimeout(barT),barT=setTimeout(()=>bar.classList.remove('show'),250)});
/* 발표 시작·종료 */
function lockEsc(){try{navigator.keyboard&&navigator.keyboard.lock&&navigator.keyboard.lock(['Escape']).catch(()=>{})}catch(_){}}
/* 전체 화면: 표준·webkit 모두 시도. 거부되거나 응답이 없으면(앱 미리보기 창·임베드·iPhone 등) 0.9초 뒤 안내를 띄운다 */
const fsEl=()=>document.fullscreenElement||document.webkitFullscreenElement;document.addEventListener('click',e=>{if(!e.target.closest)return;const b=e.target.closest('.toolbar button,#prev,#next');if(b)document.querySelectorAll('dialog.drawer[open]').forEach(o=>o.close())},true);let fsT=0,fsTry=0,autoP=false;
const fsn=document.createElement('div');fsn.id='fsnote';fsn.setAttribute('role','status');document.body.appendChild(fsn);
function inFrame(){try{return window.self!==window.top}catch(_){return true}}
function goFull(){const d=document.documentElement,f=d.requestFullscreen||d.webkitRequestFullscreen;let r;try{r=f&&f.call(d,{navigationUI:'hide'})}catch(_){}if(r&&r.then)r.then(lockEsc,()=>{});clearTimeout(fsT);fsT=setTimeout(()=>{if(presenting&&!fsEl())fsFail()},900)}
function fsFail(){fsTry++;const fr=inFrame();refs=!fr&&fsTry<2;if(autoP){autoP=false;if(!fr){flash('화면을 한 번 클릭하면 전체 화면으로 바뀝니다',4000);return}}
fsn.innerHTML=fr?'<span>이 창(미리보기·임베드)에서는 전체 화면이 막혀 있습니다</span><button type="button" data-a="new">새 창에서 열기</button><button type="button" class="x" data-a="x">닫기</button>':'<span>브라우저가 전체 화면을 막았습니다 · <b>F11</b>(맥 <b>Ctrl+Cmd+F</b>)로 켜 주세요</span><button type="button" class="x" data-a="x">닫기</button>';fsn.classList.add('on')}
fsn.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;fsn.classList.remove('on');if(b.dataset.a==='new')openNew()});
function openNew(){const h='#p'+(current+1)+'-present',url=/^(https?|file):/.test(location.href)?location.href.split('#')[0]+h:URL.createObjectURL(new Blob([cleanHtml()],{type:'text/html'}))+h;let w=null;try{w=window.open(url,'_blank')}catch(_){}if(!w){downloadHtml((document.title||'deck')+'.html');flash('새 창이 막혀 파일을 내려받았습니다 · 내려받은 파일을 브라우저로 열어 발표하세요',5000)}}
function setPresent(on){if(on&&editing)setEditing(false);if(on===presenting)return;presenting=on;BC.toggle('present',on);$('mode').querySelector('span').textContent=on?'발표 종료':'발표 시작';$('mode').title=on?'발표 종료 (Esc)':'발표 시작 (F)';bar.classList.remove('show');refs=false;
if(!on){setTool('none',true);toc(false);ky.classList.remove('open');try{navigator.keyboard&&navigator.keyboard.unlock()}catch(_){}clearTimeout(fsT);fsn.classList.remove('on');if(fsEl())try{(document.exitFullscreen||document.webkitExitFullscreen).call(document)}catch(_){}}else if(!fsEl())goFull();
{const k=$('toast');k.innerHTML=hint0;k.classList.toggle('on',on);clearTimeout(ft);if(on)ft=setTimeout(()=>k.classList.remove('on'),4000)}if(on)stepEnter(current,false);else countReset();show(current)}
$('mode').onclick=()=>setPresent(!presenting);
/* 화면 전환 효과(발표 중): #deck의 data-transition = fade(기본, 서서히 나타남) · slide(진행 방향으로 살짝 밀며 나타남) · none. 여러 쪽을 건너뛰면 fade. 움직임 줄이기 설정이면 즉시 전환 */
function animIn(w,d){const s=w.firstElementChild,dk=$('deck').dataset.transition,m=s.dataset.transition||(dk!=='none'&&(s.matches('.divider')||(wraps[current-(d||1)]&&wraps[current-(d||1)].firstElementChild.matches('.divider')))?'zoom':dk)||'fade';if(m==='none')return;const c=m==='slide'?(!d?'tp-fade':d>0?'tp-next':'tp-prev'):({zoom:'tp-zoom',up:'tp-up',wipe:'tp-wipe'})[m]||'tp-fade';w.classList.remove('tp-next','tp-prev','tp-fade','tp-zoom','tp-up','tp-wipe');void w.offsetWidth;w.classList.add(c);clearTimeout(w._at);w._at=setTimeout(()=>w.classList.remove(c),700)}
/* 화면 크기 추적: 창·전체 화면·앱 미리보기 창이 바뀌면 resize 이벤트가 오지 않아도 다시 맞춘다 */
{const v=document.createElement('div');v.id='vp';v.setAttribute('aria-hidden','true');v.style.cssText='position:fixed;inset:0;visibility:hidden;pointer-events:none;z-index:-1';document.body.appendChild(v);
let fr=0;const refit=()=>{cancelAnimationFrame(fr);fr=requestAnimationFrame(fit)};try{new ResizeObserver(refit).observe(v)}catch(_){}
document.addEventListener('fullscreenchange',refit);
/* 안전망: 크기 변경 신호(resize·관찰자)가 늦거나 오지 않는 환경(F11, 화면 연결·배율 변경, 미리보기 창)이 있어 0.4초마다 화면 크기를 직접 비교해 달라졌으면 다시 맞춘다 */
let fitVW=0,fitVH=0;setInterval(()=>{const a=v.clientWidth,b=v.clientHeight;if(a&&b&&(a!==fitVW||b!==fitVH)){fitVW=a;fitVH=b;fit()}},400);window.visualViewport&&visualViewport.addEventListener('resize',refit);
$('mode').addEventListener('click',()=>{[60,200,500,1000].forEach(ms=>setTimeout(fit,ms))})}
['fullscreenchange','webkitfullscreenchange'].forEach(t=>document.addEventListener(t,()=>{if(fsEl()){fsn.classList.remove('on');return}if(!presenting)return;
const busy=tool!=='none'||ol.classList.contains('open')||ky.classList.contains('open')||Date.now()-toolOff<600;
if(busy){setTool('none',true);toc(false);ky.classList.remove('open');refs=true;flash('도구를 껐습니다 · 화면을 한 번 클릭하면 전체 화면으로 돌아갑니다',3500)}else setPresent(false)}));
/* 도구 전환 */
function setTool(t,quiet){if(editing||(t==='laser'&&!presenting))t='none';if(t===tool)return;if(tool!=='none')toolOff=Date.now();tool=t;cs=null;BC.toggle('laser',t==='laser');BC.toggle('pen',t==='pen');$('lz').classList.toggle('on',t==='laser');$('pn').classList.toggle('on',t==='pen');updPen();if(t==='pen')pbShow(2500);
if(!quiet)flash(t==='laser'?'레이저 포인터 · 누른 채 움직이면 궤적 · 더블클릭·← →로 쪽 이동 · Esc 해제':t==='pen'?'펜 · 화면 아래로 마우스를 가져가면 펜 막대':'일반 모드 · 클릭·휠·드래그로 쪽 이동',t==='none'?1200:2000)}
const toggleTool=t=>setTool(tool===t?'none':t);
$('lz').onclick=()=>toggleTool('laser');
/* 클릭으로 넘기기 켜기·끄기(K, 상단 ‘클릭 넘김’) — 이 브라우저에 기억 */
let clickNav=true;try{clickNav=localStorage.getItem('tpdeck-clicknav')!=='0'}catch(_){}$('ck').classList.toggle('on',clickNav);
function setClickNav(v,msg){clickNav=v;$('ck').classList.toggle('on',v);try{localStorage.setItem('tpdeck-clicknav',v?'1':'0')}catch(_){}if(msg)flash(v?'클릭으로 넘기기 켜짐':'클릭으로 넘기기 꺼짐 · 키보드·휠·드래그로 이동',1800)}
$('ck').onclick=()=>setClickNav(!clickNav,true);
/* 검은·흰 화면(B · . / W · ,) — 발표용 리모컨의 화면 끄기 버튼 대응. 아무 키나 클릭으로 복귀 */
const bk=document.createElement('div');bk.id='blank';document.body.appendChild(bk);let blankOn=false;
function blank(c){blankOn=!!c;bk.style.background=c||'';bk.classList.toggle('on',blankOn);if(blankOn){bar.classList.remove('show');pb.classList.add('hide')}}
bk.addEventListener('click',()=>blank(false));
/* 저장하지 않은 편집이 있으면 창을 닫거나 새로고침할 때 경고 */
document.addEventListener('input',()=>{if(editing){markDirty(true);densUpdate()}});
/* 콘텐츠 밀도 배지(편집 모드): 쪽별 단계·글자 수, 기준 초과 시 빨강, 클릭하면 단계 변경 */
const DENS={1:['여유',100,2,0,115],2:['표준',200,3,4,100],3:['상세',350,4,7,88],4:['밀집',600,6,12,78]};
function densUpdate(){if(!editing)return;wraps.forEach(w=>{const s=w.firstElementChild,m=s.querySelector('main');let g=w.querySelector(':scope>.dens');if(!m||s.matches('.cover,.thanks,.divider,.agenda-page')){g&&g.remove();return}
const dk=$('deck').dataset.density,lv=+(s.dataset.density||dk)||2,[nm,c,bl,rw,pc]=DENS[lv]||DENS[2],ch=m.innerText.replace(/\s+/g,'').length,b=m.children.length,r=m.querySelectorAll('tbody tr').length,over=m.scrollHeight>m.clientHeight+1||s.scrollHeight>s.clientHeight+1,much=ch>c||b>bl||r>rw;
if(!g){g=document.createElement('span');g.className='dens';g.setAttribute('role','note');w.appendChild(g)}
g.textContent='밀도 '+lv+' '+nm+' · 글자 '+pc+'% · '+ch+'자'+(over?' · 쪽을 넘침':'');g.classList.toggle('warn',over);g.title=(over?'내용이 쪽을 넘칩니다(밀도를 올리거나 쪽을 나누세요) · ':'')+(much?'권장 분량보다 많음 · ':'')+'글자 '+ch+'(권장 '+c+') · 블록 '+b+'(권장 '+bl+') · 표 행 '+r+'(권장 '+rw+')'})}
document.addEventListener('pointerup',()=>{if(editing)setTimeout(densUpdate,0)});document.addEventListener('keyup',()=>{if(editing)densUpdate()});
/* 목차 쪽 항목: 누르면 그 쪽으로 */
$('deck').addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('.agenda a,.div-list a');if(!a||editing)return;e.preventDefault();e.stopPropagation();const m=/#p(\d+)/.exec(a.getAttribute('href')||'');if(m)show(+m[1]-1,true)},true);addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});$('pn').onclick=()=>toggleTool('pen');
const lz=document.createElement('div');lz.id='laser';document.body.appendChild(lz);/* 마우스·터치·펜을 모두 따라간다. 로고·링크를 누른 채 끌어도 브라우저의 끌어 놓기가 포인터를 멈추지 않게 막는다 */['pointermove','pointerdown','mousemove'].forEach(t=>addEventListener(t,e=>{lz.style.left=e.clientX+'px';lz.style.top=e.clientY+'px'},{capture:true,passive:true}));addEventListener('dragstart',e=>{if(presenting)e.preventDefault()},true);
/* 레이저 잔상: 포인터 모드에서 누른 채 움직이면 붉은 궤적이 0.7초 남았다 사라진다(쪽은 넘어가지 않음). 포인터 모드의 쪽 넘김은 더블클릭(왼쪽 1/3 이전)과 키보드 */
const tr=document.createElement('canvas');tr.id='trail';document.body.appendChild(tr);const tx=tr.getContext('2d');let trail=[],trOn=false,trRaf=0,trS=0;
function trDraw(){const d=devicePixelRatio||1,W=innerWidth,H=innerHeight;if(tr.width!==Math.round(W*d)||tr.height!==Math.round(H*d)){tr.width=Math.round(W*d);tr.height=Math.round(H*d);tr.style.width=W+'px';tr.style.height=H+'px'}tx.setTransform(d,0,0,d,0,0);tx.clearRect(0,0,W,H);const now=performance.now();trail=trail.filter(p=>now-p.t<700);tx.lineCap=tx.lineJoin='round';for(let i=1;i<trail.length;i++){const a=trail[i-1],b=trail[i];if(a.s!==b.s)continue;const k=1-(now-b.t)/700;tx.strokeStyle='rgba(255,42,31,'+(.85*k).toFixed(3)+')';tx.lineWidth=2+5*k;tx.beginPath();tx.moveTo(a.x,a.y);tx.lineTo(b.x,b.y);tx.stroke()}trRaf=trail.length?requestAnimationFrame(trDraw):0}
document.addEventListener('pointerdown',e=>{if(tool!=='laser'||e.button!==0||inUI(e.target))return;trOn=true;trS++;trail.push({x:e.clientX,y:e.clientY,t:performance.now(),s:trS})},true);
addEventListener('pointermove',e=>{if(!trOn)return;trail.push({x:e.clientX,y:e.clientY,t:performance.now(),s:trS});if(!trRaf)trRaf=requestAnimationFrame(trDraw)});['pointerup','pointercancel'].forEach(t=>addEventListener(t,()=>{trOn=false}));
$('deck').addEventListener('dblclick',e=>{if(!presenting||editing||tool!=='laser')return;show(current+(e.clientX<innerWidth/3?-1:1))});
/* 펜: 쪽별 캔버스에 쪽 좌표 비율로 저장(창 크기가 바뀌어도 위치 유지, 인쇄 제외) */
const strokes={},PEN={r:['#e11d1d',.0042],u:['#1a56db',.0042],y:['rgba(255,214,0,.42)',.022]};let pc='r',cs=null,csI=0;
const nrm=(e,c)=>{const r=c.getBoundingClientRect();return[(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height]};
const inks=wraps.map((w,i)=>{const c=document.createElement('canvas');c.className='ink';w.appendChild(c);
c.addEventListener('pointerdown',e=>{if(tool!=='pen'||e.button!==0)return;e.preventDefault();e.stopPropagation();c.setPointerCapture(e.pointerId);csI=i;pb.classList.add('hide');cs={c:PEN[pc][0],w:PEN[pc][1],p:[nrm(e,c)]};(strokes[i]=strokes[i]||[]).push(cs);redraw(i)});
c.addEventListener('pointermove',e=>{if(cs&&csI===i){cs.p.push(nrm(e,c));redraw(i)}});const end=()=>{cs=null};c.addEventListener('pointerup',end);c.addEventListener('pointercancel',end);return c});
function redraw(only){const d=window.devicePixelRatio||1;inks.forEach((c,i)=>{if(only!==undefined&&only!==i)return;const w=parseFloat(wraps[i].style.width)||0,h=parseFloat(wraps[i].style.height)||0;if(!w)return;const W=Math.round(w*d),H=Math.round(h*d);if(c.width!==W||c.height!==H){c.width=W;c.height=H}const x=c.getContext('2d');x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,w,h);x.lineCap=x.lineJoin='round';for(const s of strokes[i]||[]){x.strokeStyle=s.c;x.lineWidth=s.w*w;x.beginPath();s.p.forEach((q,j)=>{j?x.lineTo(q[0]*w,q[1]*h):x.moveTo(q[0]*w,q[1]*h)});if(s.p.length===1)x.lineTo(s.p[0][0]*w+.1,s.p[0][1]*h);x.stroke()}})}
const penUndo=()=>{(strokes[current]||[]).pop();redraw(current)},penClear=all=>{if(all)for(const q in strokes)delete strokes[q];else delete strokes[current];redraw()};
const pb=document.createElement('div');pb.id='penbar';pb.setAttribute('role','toolbar');pb.setAttribute('aria-label','펜 도구');
pb.innerHTML='<button data-c="r" title="빨간 펜 (R)"><i style="background:#e11d1d"></i></button><button data-c="u" title="파란 펜 (U)"><i style="background:#1a56db"></i></button><button data-c="y" title="형광펜 (Y)"><i class="hl"></i></button><span class="sep"></span><button data-a="undo" title="마지막 획 취소 (Z · 우클릭)"><svg viewBox="0 0 16 16"><path d="M3.5 6.5h6a3.5 3.5 0 0 1 0 7H6M3.5 6.5L6 4M3.5 6.5L6 9"/></svg></button><button data-a="clear" title="이 쪽 필기 지움 (X)"><svg viewBox="0 0 16 16"><path d="M9.5 3.5l3 3-6 6H3.5v-3zM7 13h6"/></svg></button><button data-a="all" title="모든 쪽 필기 지움 (Shift+X)"><svg viewBox="0 0 16 16"><path d="M3 4.5h10M6.5 4.5V3h3v1.5M4.5 4.5l.6 8.5h5.8l.6-8.5"/></svg></button><span class="sep"></span><button data-a="prev" title="이전 쪽 (←)"><svg viewBox="0 0 16 16"><path d="M10 3.5L5.5 8l4.5 4.5"/></svg></button><b id="pbcount"></b><button data-a="next" title="다음 쪽 (→)"><svg viewBox="0 0 16 16"><path d="M6 3.5L10.5 8 6 12.5"/></svg></button><span class="sep"></span><button data-a="off" class="off" title="펜 끄기 · 필기 유지 (Esc · P)"><svg viewBox="0 0 16 16"><path d="M4 4l8 8M12 4l-8 8"/></svg></button><button data-a="wipe" class="wipe" title="모든 쪽 필기를 지우고 펜 끄기 (Shift+P)">지우고 끄기</button>';
document.body.appendChild(pb);
pb.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;b.blur();if(b.dataset.c){pc=b.dataset.c;updPen();return}({undo:penUndo,clear:()=>penClear(false),all:()=>penClear(true),prev:()=>show(current-1),next:()=>show(current+1),off:()=>setTool('none'),wipe:()=>{penClear(true);setTool('none');flash('필기를 지우고 펜을 껐습니다',1400)}})[b.dataset.a]()});
/* 펜 막대 자동 숨김: 켤 때·단축키 사용 시·마우스가 화면 아래쪽에 오면 보이고, 그리는 동안·2초 뒤 숨김 */
let pbT;function pbShow(ms){pb.classList.remove('hide');clearTimeout(pbT);pbT=setTimeout(()=>{if(!pb.matches(':hover'))pb.classList.add('hide')},ms||2000)}
addEventListener('mousemove',e=>{if(tool==='pen'&&!cs&&e.clientY>innerHeight-80)pbShow(1500)});
function updPen(){pb.querySelectorAll('[data-c]').forEach(b=>b.classList.toggle('on',b.dataset.c===pc));$('pbcount').textContent=(current+1)+' / '+wraps.length}
/* 목차 · 섹션 */
const info=wraps.map((w,i)=>{const s=w.firstElementChild,n=s.querySelector('.section-number')||s.querySelector('.div-num'),nm=s.querySelector('.section-name')||s.querySelector('.divider h2'),h=s.querySelector('h2')||s.querySelector('h1');return{i,sec:n?n.textContent.trim():(s.classList.contains('cover')?'표지':s.classList.contains('agenda-page')?'목차':'마무리'),name:nm?nm.textContent.trim():'',t:(h?h.innerText:s.getAttribute('aria-label')||'').replace(/\s+/g,' ').trim()}});
const ol=document.createElement('aside');ol.id='outline';ol.setAttribute('aria-label','목차');
/* 목차 패널: 섹션(번호·이름·쪽 범위) 아래에 쪽을 들여 쓰고, 표지·목차·마무리는 따로 한 줄. 긴 제목은 한 줄로 줄이고(…) 마우스를 올리면 전체 제목 */
{const el=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e},clean=t=>t.replace(/^\d+쪽:\s*/,''),
 head=el('div','ol-head'),hb=el('b','','목차'),pos=el('span','ol-pos'),x=el('button','ol-x','닫기');x.type='button';x.setAttribute('aria-label','목차 닫기');head.append(hb,pos,x);ol.appendChild(head);
 const list=el('nav','ol-list');list.setAttribute('aria-label','쪽 목록');ol.appendChild(list);
 const row=(f,cls)=>{const b=el('button','ol-item '+cls);b.type='button';b.dataset.i=f.i;const t=clean(f.t)||'(제목 없음)';b.title=(f.i+1)+'쪽 · '+t;b.append(el('b','ol-no',String(f.i+1)),el('span','ol-t',t));return b};
 let sec=null,key=null;
 for(const f of info){const isSec=/^\d+$|^부록$/.test(f.sec);
  if(!isSec){sec=null;key=null;const r=row(f,'ol-solo');r.insertBefore(el('i','ol-tag',f.sec),r.lastChild);list.appendChild(r);continue}
  const k=f.sec+'|'+f.name;if(k!==key){key=k;sec=el('section','ol-sec');sec.dataset.key=k;const h=el('button','ol-sh');h.type='button';h.dataset.i=f.i;h.title=f.sec+' '+f.name+' 첫 쪽으로';h.append(el('b','ol-badge',f.sec),el('strong','ol-name',f.name||'섹션'),el('em','ol-range'));sec.appendChild(h);list.appendChild(sec)}
  sec.appendChild(row(f,'ol-page'))}
 list.querySelectorAll('.ol-sec').forEach(s=>{const n=[...s.querySelectorAll('.ol-page')].map(b=>+b.dataset.i+1),r=s.querySelector('.ol-range');r.textContent=n.length>1?n[0]+'–'+n[n.length-1]+'쪽':n[0]+'쪽'});
 x.onclick=e=>{e.stopPropagation();toc(false)}}
/* 목차가 열려 있을 때 ↑↓ 항목 이동 · Home/End · Enter 이동 */
function olKey(e){const k=e.key;if(!['ArrowDown','ArrowUp','Home','End','Enter'].includes(k))return false;const it=[...ol.querySelectorAll('.ol-item,.ol-sh')];if(!it.length)return false;let i=it.indexOf(document.activeElement);e.preventDefault();e.stopImmediatePropagation();
 if(k==='Enter'){(it[i]||it[0]).click();return true}i=k==='Home'?0:k==='End'?it.length-1:Math.max(0,Math.min(it.length-1,(i<0?it.findIndex(b=>b.classList.contains('cur')):i)+(k==='ArrowDown'?1:-1)));it[i].focus();return true}
document.body.appendChild(ol);
function toc(on){if(on===undefined)on=!ol.classList.contains('open');ol.classList.toggle('open',on);if(on){ol.querySelectorAll('.ol-item').forEach(a=>{const c=+a.dataset.i===current;a.classList.toggle('cur',c);if(c)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});ol.querySelectorAll('.ol-sec').forEach(s=>s.classList.toggle('cur-sec',!!s.querySelector('.ol-item.cur')));const p=ol.querySelector('.ol-pos');if(p)p.textContent=(current+1)+' / '+wraps.length+'쪽';const c=ol.querySelector('.ol-item.cur');if(c){c.scrollIntoView({block:'center'});try{c.focus({preventScroll:true})}catch(_){}}}else if(ol.contains(document.activeElement))document.activeElement.blur()}
$('toc').onclick=()=>toc();$('count').onclick=()=>toc();
ol.addEventListener('click',e=>{const t=e.target.closest('[data-i]');if(t){show(+t.dataset.i,true);toc(false)}});
document.addEventListener('pointerdown',e=>{if(ol.classList.contains('open')&&!e.target.closest('#outline,#toc,#count'))toc(false)},true);
const secKey=i=>info[i].sec+'|'+info[i].name,secStart=i=>{while(i>0&&secKey(i-1)===secKey(i))i--;return i};
function secMove(d){let s=secStart(current);if(d<0){show(current>s?s:(s>0?secStart(s-1):0));return}let j=current;while(j<wraps.length-1&&secKey(j+1)===secKey(current))j++;show(Math.min(j+1,wraps.length-1))}
/* 마우스로 쪽 넘기기 (도구에 따라) */
let sw=null,swDone=0;
document.addEventListener('pointerdown',e=>{if(!presenting||editing||e.button!==0||inUI(e.target))return;if(refs){refs=false;goFull();swDone=Date.now();return}if(tool!=='none')return;sw={x:e.clientX,y:e.clientY}},true);
document.addEventListener('pointerup',e=>{if(!sw)return;const dx=e.clientX-sw.x,dy=e.clientY-sw.y,ax=Math.abs(dx),ay=Math.abs(dy);sw=null;if(Math.max(ax,ay)<60)return;swDone=Date.now();const d=(ax>=ay?dx:dy)<0?1:-1,before=current;show(current+d);if(current!==before)flash((d>0?'다음 ':'이전 ')+(current+1)+' / '+wraps.length)},true);
$('deck').addEventListener('click',e=>{if(!presenting||editing||tool!=='none'||Date.now()-swDone<400||inUI(e.target))return;if(e.clientY<48){barShow(3000);return}if(!clickNav)return;show(current+(e.clientX<innerWidth/3?-1:1))});
/* 휠(보기·발표 공통): 마우스 휠은 한 칸에 한 쪽, 터치패드는 한 번 쓸기(관성 포함)에 한 쪽. 터치패드는 0.25초 멈춘 뒤에야 다음 쓸기를 받는다 */
let wLock=false,wEnd,wPrev=0,wNav=0;function wheelNav(e){const now=Date.now(),gap=now-wPrev,dy=e.deltaMode?e.deltaY*40:e.deltaY;wPrev=now;if(Math.abs(dy)<4)return;const d=dy>0?1:-1;
if(Math.abs(dy)>=50&&gap>=60&&!wLock){if(now-wNav<150)return;wNav=now;show(current+d);return}clearTimeout(wEnd);wEnd=setTimeout(()=>wLock=false,250);if(wLock)return;wLock=true;wNav=now;show(current+d)}
addEventListener('wheel',e=>{if(!presenting||editing||e.ctrlKey||tool!=='none'||inUI(e.target))return;wheelNav(e)},{passive:true});
document.addEventListener('wheel',e=>{if(presenting||editing||e.ctrlKey||inUI(e.target))return;e.preventDefault();wheelNav(e)},{passive:false});
addEventListener('contextmenu',e=>{if(tool!=='pen'||inUI(e.target))return;e.preventDefault();penUndo()});
/* 키보드 (한 곳) */
addEventListener('keydown',e=>{const k=e.key,c=k.toLowerCase(),stop=()=>{e.preventDefault();e.stopImmediatePropagation()};
if(blankOn){if(!e.ctrlKey&&!e.metaKey&&!e.altKey){stop();blank(false)}return}
if(e.target.closest&&e.target.closest('.timer-in,.sim input'))return;if(presenting&&!editing&&timerKey(e,stop))return;
if(k==='F5'&&!e.ctrlKey){stop();if(!presenting)setPresent(true);return}
{const dl=document.querySelector('dialog[open]');if(dl){if(k==='Escape'){stop();dl.close()}return}}
if(ol.classList.contains('open')&&olKey(e))return;
if(k==='Escape'){if(editing)return;stop();if(ky.classList.contains('open')){ky.classList.remove('open');return}if(ol.classList.contains('open')){toc(false);return}if(nb){nb='';flash('쪽 번호 입력 취소',900);return}if(tool!=='none'){setTool('none');return}if(presenting)setPresent(false);return}
if(e.ctrlKey||e.metaKey||e.altKey||(editing&&(typing||sel)))return;
const nx=k==='ArrowRight'||k==='PageDown'||(presenting&&(k==='ArrowDown'||(k===' '&&!e.shiftKey))),pv=k==='ArrowLeft'||k==='PageUp'||(presenting&&(k==='ArrowUp'||(k===' '&&e.shiftKey)));
if(nx||pv){stop();show(current+(nx?1:-1));return}if(editing)return;
if(k==='Home'||k==='End'){stop();show(k==='Home'?0:wraps.length-1);return}
if(k==='?'||c==='h'){ky.classList.toggle('open');return}if(c==='g'){toc();return}if(k==='['||k===']'){secMove(k===']'?1:-1);return}
if(c==='f'){if(presenting&&refs){refs=false;goFull()}else setPresent(!presenting);return}if(c==='e'){if(!presenting)setEditing(true);return}
if(c==='p'){if(e.shiftKey&&tool==='pen'){penClear(true);setTool('none');flash('필기를 지우고 펜을 껐습니다',1400);return}toggleTool('pen');return}
if(tool==='pen'&&'ruyzx'.includes(c))pbShow(1500);if(tool==='pen'){if(PEN[c]){pc=c;updPen();flash({r:'빨간 펜',u:'파란 펜',y:'형광펜'}[c],1000);return}if(c==='z'){penUndo();return}if(c==='x'){penClear(e.shiftKey);return}}
if(!presenting)return;if(c==='b'||k==='.'){blank('#000');return}if(c==='w'||k===','){blank('#fff');return}if(c==='k'){setClickNav(!clickNav,true);return}if(c==='l'){toggleTool('laser');return}if(c==='m'){barShow(3000);return}
if(/^\d$/.test(k)){nb=(nb.length>=3?'':nb)+k;flash('→ '+nb+'쪽  (Enter 이동 · Esc 취소)',2500);clearTimeout(nt);nt=setTimeout(()=>nb='',2500);return}
if(k==='Enter'&&nb){stop();const n=Math.max(1,Math.min(wraps.length,+nb));nb='';show(n-1,true);flash(n+' / '+wraps.length+'쪽')}},true);
/* 단축키 도움말(?) */
const ky=document.createElement('div');ky.id='keys';ky.setAttribute('role','dialog');ky.setAttribute('aria-label','단축키');
{const R=[['쪽 이동 · 키보드',[['← →','이전 · 다음'],['PgUp PgDn','이전 · 다음'],['Space ↓ ↑','발표 중 다음 · 이전'],['숫자 Enter','쪽 번호로'],['Home End','처음 · 끝'],['[ ]','이전 · 다음 섹션'],['G','목차']]],
['쪽 이동 · 마우스(발표)',[['클릭','다음 (왼쪽 1/3 이전)'],['K','클릭 넘김 켜기 · 끄기'],['휠 · 드래그','다음 · 이전'],['포인터 중','더블클릭으로만 (누른 채 그리면 궤적)'],['펜 중','넘기지 않음']]],
['모드 · 도구',[['F · F5','발표 시작 · 종료'],['B · .','검은 화면 (아무 키로 복귀)'],['W · ,','흰 화면'],['E','편집 모드'],['L','레이저 포인터'],['P','펜 켜기 · 끄기'],['M','상단 메뉴'],['Esc','한 단계씩 해제'],['?','도움말']]],
['발표 효과',[['→ Space','다음 등장 단계 (끝나면 다음 쪽)'],['←','이전 단계'],['타이머 쪽 Space','시작 · 멈춤'],['타이머 쪽 ↑ ↓','1분 늘리기 · 줄이기']]],
['펜',[['R U Y','빨강 · 파랑 · 형광'],['Z','획 취소 (우클릭)'],['X','이 쪽 지움'],['Shift X','모든 쪽 지움'],['Shift P','지우고 끄기']]],
['편집 모드',[['클릭 · 드래그','선택 · 이동'],['더블클릭 Enter','글 수정'],['Ctrl C · V','복사 · 붙여넣기'],['Ctrl D','복제'],['Delete','삭제'],['Ctrl Z','되돌리기'],['Ctrl S','편집본 저장']]]];
const key=a=>a.split(' · ').map(g=>g.split(' ').map(x=>/^[가-힣]/.test(x)?x:'<kbd>'+x+'</kbd>').join(' ')).join(' · ');
let html='<div class="kh-top"><h4>단축키</h4><span>Esc 또는 바깥 클릭으로 닫기</span></div><div class="cols">';for(const[s,rows]of R){html+='<section><div class="sub">'+s+'</div><dl>'+rows.map(([a,b])=>'<dt>'+key(a)+'</dt><dd>'+b+'</dd>').join('')+'</dl></section>'}ky.innerHTML=html+'</div>';document.body.appendChild(ky)}
$('kh').onclick=()=>ky.classList.toggle('open');
document.addEventListener('pointerdown',e=>{if(ky.classList.contains('open')&&!e.target.closest('#keys,#kh'))ky.classList.remove('open')},true);
/* ===== 발표 효과(선택) =====
 순차 등장: data-step="1"·"2"… 붙인 요소가 발표 중 → · Space · 클릭마다 번호 순으로 나타난다(같은 번호는 함께). 다 나오면 다음 쪽, ←는 한 단계씩 되돌림. 보기·편집·인쇄에서는 모두 보인다.
 숫자 올라가기: data-count 붙인 요소의 첫 숫자가 그 쪽(또는 그 단계)이 나타날 때 0부터 올라간다. 끝나면 원래 글자 그대로.
 타이머 쪽: .timer(data-min=분). 버튼·입력칸, 발표 중 Space 시작·멈춤, ↑↓ 1분. 참여형 계산기: .sim(data-formula에 v를 쓴 산식, data-cells 격자 칸 수). */
const RM=matchMedia('(prefers-reduced-motion: reduce)');
function countUp(el){const tn=[...el.childNodes].find(n=>n.nodeType===3&&/\d/.test(n.textContent));if(!tn)return;if(el._fin===undefined)el._fin=tn.textContent;const fin=el._fin,m=fin.match(/\d[\d,]*(\.\d+)?/);if(!m||RM.matches){tn.textContent=fin;return}
const num=parseFloat(m[0].replace(/,/g,'')),dec=(m[1]||'').length?m[1].length-1:0,comma=m[0].includes(','),t0=performance.now();cancelAnimationFrame(el._raf);
const tick=t=>{const p=Math.min(1,(t-t0)/900),v=num*(1-Math.pow(1-p,3));let s=v.toFixed(dec);if(comma)s=Number(s).toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec});tn.textContent=p<1?fin.replace(m[0],s):fin;if(p<1)el._raf=requestAnimationFrame(tick)};el._raf=requestAnimationFrame(tick)}
function countReset(){document.querySelectorAll('[data-count]').forEach(el=>{cancelAnimationFrame(el._raf);if(el._fin!==undefined){const tn=[...el.childNodes].find(n=>n.nodeType===3&&/\d/.test(n.textContent));if(tn)tn.textContent=el._fin}})}
const hidden=el=>{const s=el.closest('[data-step]');return s&&!s.classList.contains('is-on')};
function stepVals(w){return[...new Set([...w.querySelectorAll('[data-step]')].map(e=>+e.dataset.step||0))].sort((a,b)=>a-b)}
function stepEnter(i,back){const w=wraps[i];typeof cjsReplay==='function'&&cjsReplay(w);typeof ecReplay==='function'&&ecReplay(w);fxEnter(w);animPage(w,back);w.querySelectorAll('[data-step]').forEach(e=>e.classList.toggle('is-on',!!back));w.querySelectorAll('[data-count]').forEach(e=>{if(!hidden(e))countUp(e)})}
function stepGo(d){const w=wraps[current],vals=stepVals(w);if(!vals.length)return false;const of=v=>[...w.querySelectorAll('[data-step]')].filter(e=>(+e.dataset.step||0)===v);
if(d>0){const v=vals.find(v=>of(v).some(e=>!e.classList.contains('is-on')));if(v===undefined)return false;of(v).forEach(e=>{e.classList.add('is-on');typeof cjsReplay==='function'&&cjsReplay(e);typeof ecReplay==='function'&&ecReplay(e);animRun(e);[e,...e.querySelectorAll('[data-count]')].forEach(c=>c.matches('[data-count]')&&countUp(c))});return true}
const v=[...vals].reverse().find(v=>of(v).some(e=>e.classList.contains('is-on')));if(v===undefined)return false;of(v).forEach(e=>e.classList.remove('is-on'));return true}
/* 타이머 쪽 */
function beep(){try{const a=new(window.AudioContext||window.webkitAudioContext)();[0,.35,.7].forEach(t=>{const o=a.createOscillator(),g=a.createGain();o.frequency.value=880;g.gain.setValueAtTime(.25,a.currentTime+t);g.gain.exponentialRampToValueAtTime(.001,a.currentTime+t+.25);o.connect(g);g.connect(a.destination);o.start(a.currentTime+t);o.stop(a.currentTime+t+.26)})}catch(_){}}
try{document.querySelectorAll('.timer').forEach(tm=>{const dg=tm.querySelector('.timer-digits'),go=tm.querySelector('[data-t=go]'),inp=tm.querySelector('.timer-in');let base=(+tm.dataset.min||10)*60000,left=base,end=0,run=false,to=0;
const fmt=ms=>{const s=Math.max(0,Math.ceil(ms/1000)),h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60,p=n=>String(n).padStart(2,'0');return(h?h+':'+p(m):p(m))+':'+p(x)};
const paint=ms=>{const t=fmt(ms),old=dg.dataset.t||'';if(old===t)return;dg.dataset.t=t;dg.textContent='';[...t].forEach((c,i)=>{const s=document.createElement('span');s.textContent=c;if(old&&c!==old[i])s.className='tk';dg.appendChild(s)})};
const tick=()=>{left=end-Date.now();paint(left);if(left<=0){run=false;left=0;tm.classList.add('done');go&&(go.textContent='시작');if(tm.dataset.sound!=='off')beep();return}to=setTimeout(tick,200)};
const start=()=>{if(left<=0)left=base;tm.classList.remove('done');end=Date.now()+left;run=true;go&&(go.textContent='멈춤');tick()};
const stop=()=>{clearTimeout(to);if(run)left=end-Date.now();run=false;go&&(go.textContent='시작')};
const set=ms=>{stop();base=left=Math.max(0,ms);tm.classList.remove('done');dg.dataset.t='';paint(left)};
const add=ms=>{if(run){end=Math.max(Date.now(),end+ms);left=end-Date.now()}else left=Math.max(0,left+ms);paint(left)};
tm._api={toggle:()=>run?stop():start(),add};
tm.addEventListener('click',e=>{const b=e.target.closest('[data-t]');if(!b)return;e.stopPropagation();({go:tm._api.toggle,minus:()=>add(-60000),plus:()=>add(60000),reset:()=>set(base)})[b.dataset.t]()});
inp&&inp.addEventListener('keydown',e=>{if(e.key!=='Enter')return;e.preventDefault();const v=inp.value.trim().replace(/\s+/g,'');let m;
if((m=/^(\d{1,2})(?::|시)(\d{1,2})?분?$/.exec(v))){const d=new Date(),h=+m[1];d.setHours(h,+(m[2]||0),0,0);if(d<Date.now()&&h<12)d.setHours(h+12);if(d<Date.now())d.setDate(d.getDate()+1);set(d-Date.now());start()}
else if((m=/^(?:(\d+)분)?(?:(\d+)초)?$/.exec(v))&&(m[1]||m[2])){set(((+m[1]||0)*60+(+m[2]||0))*1000)}else if(/^\d+(\.\d+)?$/.test(v))set(parseFloat(v)*60000);inp.blur()});
paint(left)})}catch(err){console.warn('타이머 쪽을 준비하지 못했습니다',err)}
function timerKey(e,stop){const tm=wraps[current].querySelector('.timer');if(!tm||!tm._api)return false;if(e.key===' '){stop();tm._api.toggle();return true}if(e.key==='ArrowUp'||e.key==='ArrowDown'){stop();tm._api.add(e.key==='ArrowUp'?60000:-60000);return true}return false}
/* 참여형 계산기 */
try{document.querySelectorAll('.sim').forEach(sm=>{const inp=sm.querySelector('input[type=range]');if(!inp)return;const out=sm.querySelector('[data-v]'),res=sm.querySelector('[data-r]'),grid=sm.querySelector('.sim-grid'),f=sm.dataset.formula||'v',fn=/^[\d\sv+\-*/().]+$/.test(f)?new Function('v','return ('+f+')'):v=>v,n=Math.min(+sm.dataset.cells||0,400),dec=+sm.dataset.round||0;
if(grid){grid.textContent='';for(let i=0;i<n;i++)grid.appendChild(document.createElement('i'))}
const upd=()=>{const v=+inp.value,x=fn(v);if(out)out.textContent=v;if(res)res.textContent=(+x.toFixed(dec)).toLocaleString('en-US');if(grid){const k=Math.round(x);[...grid.children].forEach((c,i)=>c.classList.toggle('on',i<k))}};inp.addEventListener('input',upd);upd()})}catch(err){console.warn('계산기를 준비하지 못했습니다',err)}
/* ===== 연출 효과(선택): 쪽 진입 연출(data-fx) · 배경 영상 · 상세 보기(쪽 안) ===== */
function fxEnter(w){const d=$('deck').dataset.fx||'';if(!d||!presenting)return;let n=0;w.querySelectorAll('h2,main>*,.cover h1,.cover-label,.cover-sub,.thanks-main>*,.div-body>*').forEach(e=>e.style.setProperty('--fi',n++));w.classList.remove('fx-in');void w.offsetWidth;w.classList.add('fx-in')}
try{const vids=[...document.querySelectorAll('video.bg-video')],RMv=matchMedia('(prefers-reduced-motion: reduce)'),vis=v=>{const r=v.getBoundingClientRect();return r.width>0&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth},sync=()=>vids.forEach(v=>{if(!document.hidden&&!RMv.matches&&vis(v))v.play().catch(()=>{});else v.pause()});
vids.forEach(v=>{v.muted=true;v.defaultMuted=true;v.loop=true;v.playsInline=true;v.setAttribute('muted','');try{new IntersectionObserver(sync,{threshold:[0,.25]}).observe(v)}catch(_){}});if(vids.length){document.addEventListener('visibilitychange',sync);addEventListener('resize',sync);setInterval(sync,1500);sync()}}catch(err){console.warn('배경 영상을 준비하지 못했습니다',err)}
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-drawer]');if(b&&!editing){const d=document.getElementById(b.dataset.drawer);if(d&&d.show){e.preventDefault();e.stopPropagation();document.querySelectorAll('dialog.drawer[open]').forEach(o=>o.close());d.show();const x=d.querySelector('.drawer-x');x&&x.focus({preventScroll:true})}return}const x=e.target.closest&&e.target.closest('.drawer-x');if(x){x.closest('dialog').close();return}if(e.target.matches&&e.target.matches('dialog.drawer[open]'))e.target.close()},true);
/* ===== 개체 효과·쪽 전환(사용자 지정) =====
 개체: data-anim="fade|up|left|right|zoom|blur|wipe|pulse" (+ data-delay·data-dur, 밀리초). data-step이 있으면 그 클릭 순서에, 없으면 쪽이 나타날 때 실행한다.
 쪽: section.sheet의 data-transition="none|fade|slide|zoom|up|wipe"가 덱 기본(#deck의 data-transition)보다 우선한다.
 편집 모드 아래 막대의 '효과·순서·전환'으로 고른다. 고르면 바로 미리 보여 주고, 되돌리기·저장에 남는다. */
const RMa=matchMedia('(prefers-reduced-motion: reduce)');
function animTime(e){e.style.animationDelay=(+e.dataset.delay||0)+'ms';e.style.animationDuration=(+e.dataset.dur||(e.dataset.anim==='pulse'?700:650))+'ms'}
function animRun(root){if(RMa.matches||!root)return;const els=root.matches&&root.matches('[data-anim]')?[root,...root.querySelectorAll('[data-anim]')]:[...root.querySelectorAll('[data-anim]')];els.forEach(e=>{if(e!==root&&hidden(e))return;e.classList.remove('a-run');animTime(e);void e.offsetWidth;e.classList.add('a-run')})}
function animPage(w,back){w.querySelectorAll('.a-run').forEach(e=>e.classList.remove('a-run'));if(!back)animRun(w)}
function animPreview(e){if(RMa.matches)return;e.classList.remove('a-prev');animTime(e);e.style.animationDelay='0ms';void e.offsetWidth;e.classList.add('a-prev');clearTimeout(e._ap);e._ap=setTimeout(()=>{e.classList.remove('a-prev');e.style.removeProperty('animation-delay');e.style.removeProperty('animation-duration')},1700)}
const fxPage=()=>(sel&&sel.closest('.sheet'))||wraps[current].firstElementChild;
function fxSync(){const a=$('anim'),o=$('order'),t=$('trans');if(!a||!o||!t)return;a.value=sel&&sel.dataset.anim||'';o.value=sel&&sel.dataset.step||'';a.disabled=o.disabled=!sel;t.value=fxPage().dataset.transition||''}
function fxSet(el,k,v){const old=el.getAttribute(k);if(v)el.setAttribute(k,v);else el.removeAttribute(k);undoStack.push({fn:()=>{if(old===null)el.removeAttribute(k);else el.setAttribute(k,old);fxSync()}});fxSync()}
if($('anim')){$('anim').onchange=e=>{if(!sel)return;fxSet(sel,'data-anim',e.target.value);if(e.target.value)animPreview(sel)};
$('order').onchange=e=>{if(!sel)return;fxSet(sel,'data-step',e.target.value)};
$('trans').onchange=e=>{fxSet(fxPage(),'data-transition',e.target.value);flash('이 쪽 전환: '+e.target.selectedOptions[0].text,1200)};
$('transall').onclick=()=>{const v=$('trans').value||'fade',d=$('deck'),old=d.dataset.transition,prev=[...document.querySelectorAll('.sheet[data-transition]')].map(s=>[s,s.dataset.transition]);d.dataset.transition=v;prev.forEach(([s])=>s.removeAttribute('data-transition'));undoStack.push({fn:()=>{old===undefined?delete d.dataset.transition:d.dataset.transition=old;prev.forEach(([s,t])=>s.dataset.transition=t);fxSync()}});fxSync();flash('모든 쪽 전환: '+$('trans').selectedOptions[0].text,1400)}}
/* ===== 차트(Chart.js, 선택) =====
 figure.cjs 안의 <script type="application/json">에 Chart.js 설정({type,data,options,ptp})을 쓴다. 색·글꼴은 그 쪽의 CSS 변수(--blue·--slate·--red·--font)에서 가져온다.
 ptp: unit(단위) · labels(값 표시) · target({value,label} 목표선) · horizontal(가로 막대) · focus(강조할 항목 번호). 데이터셋 ptp:"forecast"는 빨강 점선(예상).
 Chart.js를 불러오지 못하면(인터넷 없음) 같은 데이터를 표로 보여 준다. 발표 중 그 쪽(또는 그 단계)이 나타날 때 차트 애니메이션을 다시 재생한다. */
const RMc=matchMedia('(prefers-reduced-motion: reduce)'),cjsEsc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]);
function cjsA(c,a){c=String(c).trim();if(c[0]!=='#')return c;if(c.length===4)c='#'+[...c.slice(1)].map(x=>x+x).join('');const n=parseInt(c.slice(1,7),16);return'rgba('+(n>>16&255)+','+(n>>8&255)+','+(n&255)+','+a+')'}
function cjsDark(c){c=String(c||'').trim();let r,g,b,a=1;if(c[0]==='#'){if(c.length===4)c='#'+[...c.slice(1)].map(x=>x+x).join('');const n=parseInt(c.slice(1,7),16);r=n>>16&255;g=n>>8&255;b=n&255}else{const m=c.match(/[\d.]+/g);if(!m||m.length<3)return true;[r,g,b]=m.map(Number);if(m[3]!=null)a=+m[3]}r=r*a+255*(1-a);g=g*a+255*(1-a);b=b*a+255*(1-a);return .299*r+.587*g+.114*b<150}
function cjsFmt(v,u){if(Array.isArray(v))return v.map(x=>cjsFmt(x,'')).join('–')+(u||'');if(v&&typeof v==='object')return'('+[v.x,v.y,v.r].filter(x=>x!=null).join(', ')+')';return(typeof v==='number'?v.toLocaleString('ko-KR'):(v==null?'':v))+(v==null?'':(u||''))}
function cjsFallback(f,cfg,why){if(f.querySelector('.cjs-fb'))return;const d=cfg.data||{},L=d.labels||[],D=d.datasets||[],u=(cfg.ptp||{}).unit||'',n=Math.max(L.length,...D.map(s=>(s.data||[]).length));let h='<table class="cjs-fb"><thead><tr><th>구분</th>'+D.map(s=>'<th>'+cjsEsc(s.label)+'</th>').join('')+'</tr></thead><tbody>';
for(let i=0;i<n;i++)h+='<tr><td>'+cjsEsc(L[i]!=null?L[i]:i+1)+'</td>'+D.map(s=>'<td>'+cjsEsc(cjsFmt((s.data||[])[i],u))+'</td>').join('')+'</tr>';f.insertAdjacentHTML('beforeend',h+'</tbody></table><p class="cjs-fb note">'+cjsEsc(why)+'</p>');const c=f.querySelector('canvas');if(c)c.style.display='none'}
const cjsPlugin={id:'ptp',afterDatasetsDraw(ch){const o=ch.options.plugins.ptp||{},C=o.colors||{},x=ch.ctx,u=o.unit||'',ff=o.font||'sans-serif',a=ch.chartArea,hz=ch.options.indexAxis==='y',sc=ch.options.scales||{},stk=!!(sc.x||{}).stacked||!!(sc.y||{}).stacked,H=Math.round(17*(o.k||1));
 /* 값 글자 자리 고르기: 후보 자리를 차례로 보며 다른 글자·막대·선의 점과 겹치지 않는 첫 자리에 그린다. 모두 막히면 첫 자리에 흰 테두리를 둘러 그린다 */
 const bars=[],pts=[],placed=[],seen=new Set(),ov=(r,q)=>r.x<q.x+q.w&&r.x+r.w>q.x&&r.y<q.y+q.h&&r.y+r.h>q.y,out=r=>r.x<a.left-4||r.x+r.w>a.right+4||r.y<a.top-24||r.y+r.h>a.bottom+2,
  box=(c,w)=>({x:c.al==='left'?c.x:c.al==='right'?c.x-w:c.x-w/2,y:c.y-H,w,h:H+2}),
  put=(s,cands,col,obs)=>{const w=x.measureText(s).width+6;let c=cands.find(k=>{const r=box(k,w);return!out(r)&&!placed.some(q=>ov(r,q))&&!obs.some(q=>ov(r,q))});const free=!!c;c=c||cands[0];placed.push(box(c,w));x.textAlign=c.al||'center';x.textBaseline='bottom';const fc=c.col||col;if(fc!=='#fff'){x.lineJoin='round';x.lineWidth=free?3:5;x.strokeStyle='rgba(255,255,255,.95)';x.strokeText(s,c.x,c.y)}x.fillStyle=fc;x.fillText(s,c.x,c.y)};
 ch.data.datasets.forEach((ds,di)=>{if(!ch.isDatasetVisible(di))return;const m=ch.getDatasetMeta(di),t=m.type||ch.config.type;m.data.forEach(el=>{const p=el.getProps(['x','y','base','width','height'],true);if(p.x==null||p.y==null||isNaN(p.x)||isNaN(p.y))return;
  if(t==='bar'){if(hz){bars.push({x:Math.min(p.x,p.base),y:p.y-p.height/2,w:Math.abs(p.x-p.base),h:p.height})}else bars.push({x:p.x-p.width/2,y:Math.min(p.y,p.base),w:p.width,h:Math.abs(p.base-p.y)})}else if(t==='line')pts.push({x:p.x-7,y:p.y-7,w:14,h:14})})});
 x.save();x.font='700 '+Math.round(15*(o.k||1))+'px '+ff;let tg=null;
 if(o.target&&o.target.value!=null){const s2=hz?ch.scales.x:ch.scales.y;if(s2){tg=s2.getPixelForValue(o.target.value);x.save();x.setLineDash([8,6]);x.lineWidth=2;x.strokeStyle=C.red;x.beginPath();hz?(x.moveTo(tg,a.top),x.lineTo(tg,a.bottom)):(x.moveTo(a.left,tg),x.lineTo(a.right,tg));x.stroke();x.restore()}}
 if(o.labels){
  ch.data.datasets.forEach((ds,di)=>{if(!ch.isDatasetVisible(di))return;const m=ch.getDatasetMeta(di),t=m.type||ch.config.type;if(!/^(bar|doughnut|pie)$/.test(t)||o.labels==='line')return;m.data.forEach((el,i)=>{const v=ds.data[i];if(v==null||typeof v==='object')return;
   if(t!=='bar'){const tot=ds.data.reduce((s,n)=>s+(+n||0),0),pc=tot?Math.round(v/tot*100):0;if(pc<5)return;const q=el.tooltipPosition();x.textAlign='center';x.textBaseline='middle';x.fillStyle=cjsDark(el.options&&el.options.backgroundColor)?'#fff':C.ink;x.fillText(pc+'%',q.x,q.y);return}
   const ic=cjsDark(el.options&&el.options.backgroundColor)?'#fff':C.ink;if(stk){const q=el.getCenterPoint();x.textAlign='center';x.textBaseline='middle';x.fillStyle=ic;x.fillText(cjsFmt(v,''),q.x,q.y);return}
   const p=el.getProps(['x','y','base','width','height'],true),s=cjsFmt(v,u),tw=x.measureText(s).width,tall=hz?Math.abs(p.x-p.base)>tw+18:Math.abs(p.base-p.y)>H+14;
   put(s,hz?[{x:p.x+6,y:p.y+H/2,al:'left'},...(tall?[{x:p.x-6,y:p.y+H/2,al:'right',col:ic}]:[]),{x:p.x+tw+20,y:p.y+H/2,al:'left'}]:[{x:p.x,y:p.y-5},...(tall?[{x:p.x,y:p.y+H+6,col:ic}]:[]),{x:p.x,y:p.y-H-11}],C.ink,pts)})});
  ch.data.datasets.forEach((ds,di)=>{if(!ch.isDatasetVisible(di))return;const m=ch.getDatasetMeta(di),t=m.type||ch.config.type;if(t!=='line'||o.labels==='bar')return;const col=typeof ds.borderColor==='string'?ds.borderColor:C.ink;m.data.forEach((el,i)=>{const v=ds.data[i];if(v==null||typeof v==='object'||el.skip||isNaN(el.y))return;const own=q=>Math.abs(q.x+7-el.x)<1&&Math.abs(q.y+7-el.y)<1,lb=cjsFmt(v,u),key=Math.round(el.x)+','+Math.round(el.y)+','+lb;if(seen.has(key))return;seen.add(key);
   put(lb,[{x:el.x,y:el.y-10},{x:el.x,y:el.y+H+10},{x:el.x+11,y:el.y+H/2,al:'left'},{x:el.x-11,y:el.y+H/2,al:'right'},{x:el.x,y:el.y-H-14}],col,bars.concat(pts.filter(q=>!own(q))))})});
 }
 if(tg!=null&&o.target.label){const s=o.target.label;put(s,hz?[{x:tg+6,y:a.top+H+2,al:'left'},{x:tg-6,y:a.top+H+2,al:'right'},{x:tg+6,y:a.bottom-4,al:'left'},{x:tg-6,y:a.bottom-4,al:'right'}]:[{x:a.right-4,y:tg-5,al:'right'},{x:a.left+6,y:tg-5,al:'left'},{x:a.right-4,y:tg+H+5,al:'right'},{x:a.left+6,y:tg+H+5,al:'left'},{x:(a.left+a.right)/2,y:tg-5}],C.redInk,bars.concat(pts))}
 x.restore()}};
function cjsBuild(f){if(f._ch||f.querySelector('.cjs-fb'))return;const sc=f.querySelector('script[type="application/json"]'),cv=f.querySelector('canvas');if(!sc||!cv)return;let cfg;try{cfg=JSON.parse(sc.textContent)}catch(e){f.insertAdjacentHTML('beforeend','<p class="cjs-fb note">차트 설정(JSON)에 오류가 있습니다</p>');return}
 if(!window.Chart){cjsFallback(f,cfg,'차트 도구를 불러오지 못해(인터넷 연결 없음) 표로 표시합니다');return}
 const cs=getComputedStyle(f),g=n=>cs.getPropertyValue(n).trim(),C={blue:g('--blue'),slate:g('--slate'),red:g('--red'),redInk:g('--red-ink'),ink:g('--ink'),muted:g('--muted'),line:g('--line'),card:g('--line-card')},FF=cs.fontFamily,K=parseFloat(g('--k'))||1,F={family:FF,size:Math.round(15*K)};
 const P=cfg.ptp||{},type=cfg.type||'bar',round=/^(doughnut|pie|polarArea)$/.test(type),pal=[C.blue,C.slate,cjsA(C.blue,.55),cjsA(C.slate,.5),cjsA(C.blue,.3),cjsA(C.slate,.28)];cfg.data=cfg.data||{};
 (cfg.data.datasets||[]).forEach((ds,i)=>{const t=ds.type||type,fc=ds.ptp==='forecast',c=fc?C.red:pal[i%pal.length];
  if(round){ds.backgroundColor??=(ds.data||[]).map((_,k)=>pal[k%pal.length]);ds.borderColor??='#fff';ds.borderWidth??=2;return}
  if(/^(line|radar|scatter|bubble)$/.test(t)){ds.borderColor??=c;ds.backgroundColor??=cjsA(c,t==='bubble'?.4:(ds.fill?.16:1));ds.pointBackgroundColor??=t==='line'||t==='radar'?'#fff':c;ds.pointBorderColor??=c;ds.borderWidth??=t==='line'?3.5:2;if(t==='line'){ds.pointRadius??=5;ds.tension??=0}if(fc)ds.borderDash??=[10,7];return}
  ds.backgroundColor??=fc?cjsA(C.red,.12):(P.focus!=null?(ds.data||[]).map((_,k)=>k===P.focus?c:C.card):c);if(fc){ds.borderColor??=C.red;ds.borderWidth??=2;ds.borderDash??=[6,4]}ds.borderRadius??=4;ds.maxBarThickness??=72});
 const o=cfg.options=cfg.options||{},pl=o.plugins=o.plugins||{};o.responsive=true;o.maintainAspectRatio=false;o.devicePixelRatio=Math.max(2,window.devicePixelRatio||1);if(RMc.matches)o.animation=false;if(P.horizontal)o.indexAxis='y';
 pl.ptp={...P,colors:C,font:FF,k:K};const lg=pl.legend=pl.legend||{};lg.position??='bottom';lg.display??=((cfg.data.datasets||[]).length>1||round);lg.labels={boxWidth:14,boxHeight:14,padding:16,color:C.ink,font:F,...(lg.labels||{})};
 const tt=pl.tooltip=pl.tooltip||{};tt.titleFont??=F;tt.bodyFont??=F;tt.callbacks=tt.callbacks||{};if(P.unit&&!tt.callbacks.label)tt.callbacks.label=c=>(c.dataset.label?c.dataset.label+': ':'')+cjsFmt(c.raw,P.unit);
 if(pl.title&&pl.title.display)pl.title.font??={family:FF,size:Math.round(17*K),weight:'700'};
 if(type==='radar'){const s=(o.scales=o.scales||{}).r=(o.scales||{}).r||{};s.grid??={color:C.line};s.angleLines??={color:C.line};s.pointLabels??={color:C.ink,font:F};s.ticks??={color:C.muted,backdropColor:'transparent',font:{family:FF,size:Math.round(12*K)}};s.beginAtZero??=true}
 else if(!round){o.scales=o.scales||{};for(const k of Object.keys(o.scales).concat(['x','y']).filter((v,i,a)=>a.indexOf(v)===i)){const s=o.scales[k]=o.scales[k]||{};s.grid=s.grid||{};s.grid.color??=C.line;s.border=s.border||{};s.border.color??=C.muted;s.ticks=s.ticks||{};s.ticks.color??=C.muted;s.ticks.font??=F;if(s.title&&s.title.display){s.title.color??=C.muted;s.title.font??=F}}}
 try{const ch=f._ch=new Chart(cv,{type,data:cfg.data,options:o,plugins:[cjsPlugin]}),rz=ch.resize.bind(ch);ch.resize=(w,h)=>rz(w===undefined&&f.clientWidth?f.clientWidth:w,h===undefined&&f.clientHeight?f.clientHeight:h);if(f.clientWidth&&f.clientHeight)ch.resize()}catch(e){cjsFallback(f,cfg,'차트 설정을 그리지 못해 표로 표시합니다')}}
function cjsInit(){document.querySelectorAll('figure.cjs').forEach(f=>{try{cjsBuild(f)}catch(err){console.warn('차트를 그리지 못했습니다',err)}})}
function cjsReplay(root){if(!root)return;[root,...root.querySelectorAll('figure.cjs')].filter(f=>f.matches&&f.matches('figure.cjs')).forEach(f=>{if(!f._ch)return;if(f.clientWidth&&f.clientHeight)f._ch.resize();if(!RMc.matches){f._ch.reset();f._ch.update()}})}
if(document.readyState==='complete')cjsInit();else addEventListener('load',cjsInit);

/* ===== 표지 장면(선택) =====
 .cover(또는 .thanks)의 data-scene 값으로 배경 그림을 넣는다. 색은 그 쪽의 CSS 변수를 따른다.
 sea: 하늘·수평선·떠오르는 해·물결(해안 도시·지역 소개·관광) · rise: 위로 오르는 곡선 하나(성과·성장) · geo: 큰 원과 천천히 도는 호 하나(기술·연구).
 움직이는 요소는 장면마다 하나뿐이고 느리다. 감사 쪽·편집 중·인쇄·움직임 줄이기 설정에서는 멈춘다. */
function sceneSVG(t){const W=(y,a,c)=>{let d='M0 '+y;for(let x=0;x<=2000;x+=100)d+=' Q'+(x+50)+' '+(y+(x/100%2?a:-a))+' '+(x+100)+' '+y;return '<path class="'+c+'" d="'+d+'" fill="none"/>'};
 const head='<svg class="scene-bg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><linearGradient id="scSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:#fff"/><stop offset="1" style="stop-color:var(--sky)"/></linearGradient><linearGradient id="scSea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--blue)"/><stop offset="1" style="stop-color:color-mix(in srgb,var(--blue),#000 38%)"/></linearGradient><linearGradient id="scFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--blue);stop-opacity:.16"/><stop offset="1" style="stop-color:var(--blue);stop-opacity:0"/></linearGradient></defs>';
 if(t==='sea')return head+'<rect width="1600" height="900" fill="url(#scSky)"/><circle cx="1240" cy="630" r="250" style="fill:var(--accent)" opacity=".16"/><circle cx="1240" cy="630" r="150" style="fill:var(--accent)"/><rect y="630" width="1600" height="270" fill="url(#scSea)"/><g stroke="#fff" stroke-linecap="round" opacity=".5"><path d="M1150 665h180M1180 695h120M1205 725h70" stroke-width="4"/></g><g stroke="#fff" stroke-width="2" opacity=".28">'+W(760,9,'sc-wave')+W(830,7,'sc-wave2')+'</g></svg>';
 if(t==='rise')return head+'<rect width="1600" height="900" fill="url(#scSky)"/><g stroke="var(--line-card)" stroke-width="1">'+[300,450,600,750].map(y=>'<path d="M760 '+y+'H1600"/>').join('')+'</g><path d="M760 820 C1000 800 1150 640 1300 470 S1500 220 1600 170 V900 H760Z" fill="url(#scFill)"/><path d="M760 820 C1000 800 1150 640 1300 470 S1500 220 1600 170" fill="none" stroke="var(--blue)" stroke-width="5" stroke-linecap="round"/><circle class="sc-pulse" cx="1520" cy="205" r="34" fill="var(--blue)" style="opacity:.2"/><circle cx="1520" cy="205" r="13" fill="var(--blue)"/></svg>';
 if(t==='geo')return head+'<rect width="1600" height="900" fill="url(#scSky)"/><g fill="none" stroke="var(--blue)"><circle cx="1240" cy="450" r="330" stroke-opacity=".12" stroke-width="2"/><circle cx="1240" cy="450" r="230" stroke-opacity=".2" stroke-width="2"/><circle cx="1240" cy="450" r="130" stroke-opacity=".3" stroke-width="2"/><g class="sc-spin"><path d="M1240 120 A330 330 0 0 1 1570 450" stroke-width="6" stroke-linecap="round"/><circle cx="1570" cy="450" r="12" fill="var(--blue)" stroke="none"/></g></g><circle cx="1240" cy="450" r="16" style="fill:var(--accent)"/></svg>';
 if(t==='lines'){let p='';const N=34;for(let k=0;k<N;k++){const f=k/(N-1),y0=680+f*120,a1=48+28*Math.sin(k*.4),a2=18*Math.cos(k*.3);let d='';for(let x=0;x<=3200;x+=40){const y=y0+a1*Math.sin(x/1600*Math.PI*2+f*2.2)+a2*Math.sin(x/800*Math.PI*2+f*4);d+=(x?'L':'M')+x+' '+y.toFixed(1)}p+='<path d="'+d+'" stroke-opacity="'+(.18+.5*Math.sin(f*Math.PI)).toFixed(2)+'"/>'}
  return head.replace('</defs>','<linearGradient id="scLine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" style="stop-color:var(--blue)"/><stop offset=".5" style="stop-color:var(--accent)"/><stop offset="1" style="stop-color:var(--blue)"/></linearGradient></defs>')+'<rect width="1600" height="900" fill="url(#scSky)"/><g class="sc-drift" fill="none" stroke="url(#scLine)" stroke-width="1.6">'+p+'</g></svg>'}
 return ''}
let sceneN=0;function sceneInit(){document.querySelectorAll('.cover[data-scene],.thanks[data-scene],.divider[data-scene]').forEach(s=>{if(s.querySelector(':scope>.scene-bg'))return;const h=sceneSVG(s.dataset.scene).replace(/sc(Sky|Sea|Fill|Line)/g,'$&'+(++sceneN));if(h)s.insertAdjacentHTML('afterbegin',h)})}
sceneInit();

/* ===== 간지 쪽 목록: .divider 안의 빈 <ol class="div-list"></ol>을 그 섹션 쪽들의 번호·제목으로 채운다(누르면 그 쪽으로) ===== */
function divLists(){wraps.forEach((w,i)=>{const s=w.firstElementChild,ol=s.matches('.divider')&&s.querySelector('ol.div-list');if(!ol||ol.children.length)return;let h='';for(let j=i+1;j<wraps.length;j++){const t=wraps[j].firstElementChild;if(t.matches('.divider,.thanks'))break;const h2=t.querySelector('h2');if(!h2)continue;h+='<li><a href="#p'+(j+1)+'"><b>'+String(j+1).padStart(2,'0')+'</b><span>'+cjsEsc(h2.textContent.trim())+'</span></a></li>'}ol.innerHTML=h})}
divLists();

/* ===== 진행 막대(섹션별 칸)와 현재 위치 =====
 화면 아래 얇은 막대가 섹션마다 칸으로 나뉘어 지금 어느 섹션의 몇 번째인지 보여 준다. 칸을 누르면 그 섹션 첫 쪽으로. 툴바 왼쪽에는 "자료 제목 › 섹션 › 쪽 제목". */
function progKey(s){if(s.matches('.cover,.agenda-page'))return['시작','표지·목차'];if(s.matches('.thanks'))return['끝','마무리'];if(s.matches('.divider')){const n=(s.querySelector('.div-num')||{}).textContent||'',t=(s.querySelector('.div-body h2')||{}).textContent||'';return[n.trim()||t.trim(),(n.trim()+' '+t.trim()).trim()]}const n=s.querySelector('header .section-number'),m=s.querySelector('header .section-name'),a=n?n.textContent.trim():'',b=m?m.textContent.trim():'';return[a||b||'·',(a+' '+b).trim()]}
const progSegs=[];(()=>{let last=null;wraps.forEach((w,i)=>{const [k,name]=progKey(w.firstElementChild);if(!last||last.k!==k){last={k,name,start:i,n:0};progSegs.push(last)}last.n++})})();
const prog=document.createElement('div');prog.id='prog';prog.setAttribute('aria-hidden','true');prog.innerHTML=progSegs.map((g,i)=>'<a data-g="'+i+'" title="'+cjsEsc(g.name)+' ('+(g.start+1)+'–'+(g.start+g.n)+'쪽)" style="flex:'+g.n+'"><i></i></a>').join('');document.body.appendChild(prog);
prog.addEventListener('click',e=>{const a=e.target.closest('a[data-g]');if(a)show(progSegs[+a.dataset.g].start,true)});
const crumb=document.createElement('span');crumb.id='crumb';{const tb=document.querySelector('.toolbar');tb&&tb.prepend(crumb)}
function chrome(){progSegs.forEach((g,i)=>{const a=prog.children[i],f=Math.max(0,Math.min(1,(current-g.start+1)/g.n));a.firstChild.style.width=(f*100)+'%';a.classList.toggle('cur',current>=g.start&&current<g.start+g.n)});
 const s=wraps[current]&&wraps[current].firstElementChild;if(!s)return;const [,sec]=progKey(s),h=s.querySelector('h2,h1');crumb.innerHTML='<b>'+cjsEsc((document.title||'').split(/ — | · /)[0])+'</b>'+(sec?' › '+cjsEsc(sec):'')+(h&&!s.matches('.cover')?' › '+cjsEsc(h.textContent.trim()):'')}
new MutationObserver(chrome).observe($('count'),{childList:true,characterData:true,subtree:true});chrome();
$('count').title='목차 열기 (G) · 숫자를 치고 Enter로 그 쪽으로 이동';

/* ===== 자체 검수: 주소 끝에 ?check를 붙여 열거나, 콘솔에서 deckCheck()
 쪽·본문의 세로·가로 넘침과 쪽 밖·본문 밖으로 나간 개체를 찾아 오른쪽 위에 목록으로 보여 준다(문제 쪽은 빨간 테두리). 보기 화면(발표 전)에서 잰다. */
function deckCheck(panel){if(presenting)setPresent(false);const out=[],desc=e=>(e.tagName.toLowerCase()+(e.className&&typeof e.className==='string'?'.'+e.className.trim().split(/\s+/)[0]:'')+' "'+(e.textContent||'').trim().slice(0,18)+'"');
 wraps.forEach((w,i)=>{const s=w.firstElementChild,R=s.getBoundingClientRect(),k=R.width/(s.offsetWidth||1),tol=2*k,iss=[],m=s.querySelector(':scope>main'),bad=new Set();
  if(s.scrollHeight>s.clientHeight+1)iss.push('쪽 세로 넘침 '+(s.scrollHeight-s.clientHeight)+'px');if(s.scrollWidth>s.clientWidth+1)iss.push('쪽 가로 넘침 '+(s.scrollWidth-s.clientWidth)+'px');
  if(m&&m.scrollHeight>m.clientHeight+1)iss.push('본문 세로 넘침 '+(m.scrollHeight-m.clientHeight)+'px');
  const M=m&&m.getBoundingClientRect();s.querySelectorAll('*').forEach(e=>{if(e.closest('.scene-bg,dialog:not([open]),.dens,.edit-box,svg *,canvas')||[...bad].some(b=>b.contains(e)))return;const r=e.getBoundingClientRect();if(r.width<1||r.height<1)return;
   if(r.right>R.right+tol||r.left<R.left-tol||r.bottom>R.bottom+tol||r.top<R.top-tol){bad.add(e);iss.push('쪽 밖: '+desc(e))}else if(M&&m.contains(e)&&(r.right>M.right+tol||r.left<M.left-tol)){bad.add(e);iss.push('본문 영역 밖: '+desc(e))}});
  s.classList.toggle('ck-bad',iss.length>0);if(iss.length)out.push({page:i+1,issues:[...new Set(iss)].slice(0,6)})});
 if(panel){let p=$('ckp');if(!p){p=document.createElement('div');p.id='ckp';document.body.appendChild(p);p.addEventListener('click',e=>{const a=e.target.closest('[data-p]');if(a)show(+a.dataset.p-1,true);if(e.target.closest('.ckx'))p.remove()})}
  p.innerHTML='<b>검수 결과 · '+(out.length?'문제 '+out.length+'쪽':'문제 없음')+'</b><button class="ckx" type="button" aria-label="닫기">✕</button>'+out.map(o=>'<a data-p="'+o.page+'"><em>'+o.page+'쪽</em>'+o.issues.map(cjsEsc).join('<br>')+'</a>').join('')}
 console.table&&console.table(out.map(o=>({쪽:o.page,문제:o.issues.join(' / ')})));return out}
window.deckCheck=deckCheck;
if(/[?&]check\b/.test(location.search))addEventListener('load',()=>setTimeout(()=>deckCheck(true),1200));
/* ===== QR 코드(선택) =====
 figure.qr의 data-qr(주소·글)을 QR 코드(SVG)로 그린다. 도구는 qrcode-generator(MIT, assets/vendor/qrcode.js)로, 덱에 넣거나 CDN으로 불러온다.
 도구가 없으면 이미 그려 둔 그림(저장본)을 그대로 두고, 그것도 없으면 주소를 글자로 보여 준다. 인쇄에도 선명하다. */
function qrDraw(f){const t=(f.dataset.qr||'').trim();if(!t)return;const old=f.querySelector('svg.qr-svg'),fb=()=>{if(!old&&!f.querySelector('.qr-fb'))f.insertAdjacentHTML('afterbegin','<p class="qr-fb">'+cjsEsc(t)+'</p>')};if(typeof qrcode!=='function'){fb();return}
 try{qrcode.stringToBytes=s=>Array.from(new TextEncoder().encode(s));const q=qrcode(0,f.dataset.qrLevel||'M');q.addData(t);q.make();const n=q.getModuleCount(),m=2,N=n+m*2;let d='';for(let r=0;r<n;r++)for(let c=0;c<n;c++)if(q.isDark(r,c))d+='M'+(c+m)+' '+(r+m)+'h1v1h-1z';
  f.querySelectorAll('svg.qr-svg,.qr-fb').forEach(e=>e.remove());f.insertAdjacentHTML('afterbegin','<svg class="qr-svg" viewBox="0 0 '+N+' '+N+'" role="img" aria-label="'+cjsEsc('QR 코드: '+t)+'" shape-rendering="crispEdges"><rect width="'+N+'" height="'+N+'" fill="#fff"/><path d="'+d+'" fill="#111"/></svg>')}catch(e){console.warn('QR 코드를 만들지 못했습니다',e);fb()}}
function qrInit(){document.querySelectorAll('figure.qr').forEach(f=>{try{qrDraw(f)}catch(e){console.warn(e)}})}

/* ===== 차트(ECharts, 선택) =====
 figure.ec 안의 <script type="application/json">에 ECharts 설정(option)과 ptp 칸({unit,labels})을 쓴다. 생키·트리맵·게이지·선버스트·히트맵·관계도처럼 Chart.js에 없는 형태에 쓴다.
 색·글꼴은 그 쪽의 CSS 변수에서 가져오고, 인쇄가 선명하도록 SVG로 그린다. 숨은 쪽은 화면에 나타날 때(크기가 생길 때) 그리고, 발표 중 그 쪽(또는 그 단계)이 나타나면 다시 재생한다.
 ECharts를 불러오지 못하면(인터넷 없음) 같은 데이터를 표로 보여 준다. */
function ecCfg(f){const sc=f.querySelector('script[type="application/json"]');if(!sc)return null;try{return JSON.parse(sc.textContent)}catch(e){return{_err:1}}}
const ecVal=v=>v&&typeof v==='object'&&!Array.isArray(v)?v.value:v;
function ecFallback(f,o,why){if(f.querySelector('.cjs-fb'))return;o=o||{};const u=(o.ptp||{}).unit||'',S=[].concat(o.series||[]),ax=[].concat(o.xAxis||[],o.yAxis||[]).find(a=>a&&Array.isArray(a.data)),row=c=>'<tr>'+c.map(x=>'<td>'+cjsEsc(x)+'</td>').join('')+'</tr>',hd=c=>'<thead><tr>'+c.map(x=>'<th>'+cjsEsc(x)+'</th>').join('')+'</tr></thead>';let h='';
 const xa=[].concat(o.xAxis||[])[0],ya=[].concat(o.yAxis||[])[0],ix=(A,v)=>typeof v==='number'?v:A.map(ecVal).indexOf(v);
 if(S[0]&&S[0].type==='heatmap'&&xa&&ya&&Array.isArray(xa.data)&&Array.isArray(ya.data)){const M=ya.data.map(()=>xa.data.map(()=>''));(S[0].data||[]).forEach(d=>{const a=Array.isArray(d)?d:(d&&d.value)||[],r=M[ix(ya.data,a[1])];if(r)r[ix(xa.data,a[0])]=cjsFmt(a[2],u)});h=hd(['구분',...xa.data.map(ecVal)])+'<tbody>'+ya.data.map((l,i)=>row([ecVal(l),...M[i]])).join('')+'</tbody>'}
 else if(ax&&S.length)h=hd(['구분',...S.map((s,i)=>s.name||'값'+(i+1))])+'<tbody>'+ax.data.map((l,i)=>row([ecVal(l),...S.map(s=>cjsFmt(ecVal((s.data||[])[i]),u))])).join('')+'</tbody>';
 else if(S[0]&&Array.isArray(S[0].links))h=hd(['출발','도착','값'])+'<tbody>'+S[0].links.map(l=>row([l.source,l.target,cjsFmt(l.value,u)])).join('')+'</tbody>';
 else if(S.some(s=>Array.isArray(s.data)&&s.data.some(d=>d&&d.name!=null)))h=hd(['구분','값'])+'<tbody>'+S.flatMap(s=>(s.data||[]).filter(d=>d&&d.name!=null).map(d=>row([d.name,cjsFmt(ecVal(d),u)]))).join('')+'</tbody>';
 f.insertAdjacentHTML('beforeend',(h?'<table class="cjs-fb">'+h+'</table>':'')+'<p class="cjs-fb note">'+cjsEsc(why)+'</p>')}
function ecTheme(f){const cs=getComputedStyle(f),g=n=>cs.getPropertyValue(n).trim(),C={blue:g('--blue'),slate:g('--slate'),ink:g('--ink'),muted:g('--muted'),line:g('--line'),card:g('--line-card')},FF=cs.fontFamily,K=parseFloat(g('--k'))||1,T={color:C.ink,fontFamily:FF,fontSize:Math.round(15*K)},ax={axisLine:{lineStyle:{color:C.muted}},axisTick:{lineStyle:{color:C.muted}},axisLabel:{color:C.muted,fontFamily:FF,fontSize:Math.round(15*K)},splitLine:{lineStyle:{color:C.line}},nameTextStyle:{color:C.muted,fontFamily:FF,fontSize:Math.round(14*K)}};
 return{color:[C.blue,C.slate,cjsA(C.blue,.55),cjsA(C.slate,.5),cjsA(C.blue,.3),cjsA(C.slate,.28)],backgroundColor:'transparent',textStyle:T,title:{textStyle:{...T,fontSize:Math.round(17*K),fontWeight:700}},legend:{bottom:0,itemWidth:14,itemHeight:14,itemGap:16,textStyle:T},tooltip:{textStyle:{fontFamily:FF,fontSize:Math.round(14*K)}},
  categoryAxis:ax,valueAxis:ax,timeAxis:ax,logAxis:ax,line:{symbolSize:9,lineStyle:{width:3.5}},bar:{itemStyle:{borderRadius:[4,4,0,0]}},pie:{itemStyle:{borderColor:'#fff',borderWidth:2}},sankey:{lineStyle:{color:'source',opacity:.28},itemStyle:{borderWidth:0},label:{color:C.ink,fontFamily:FF,fontSize:Math.round(15*K)}},
  treemap:{breadcrumb:{show:false},roam:false,nodeClick:false,itemStyle:{borderColor:'#fff',borderWidth:2,gapWidth:2},label:{fontFamily:FF,fontSize:Math.round(17*K)}},sunburst:{itemStyle:{borderColor:'#fff',borderWidth:2},label:{fontFamily:FF,fontSize:Math.round(14*K)}},graph:{symbolSize:44,label:{show:true,position:'bottom',distance:8,color:C.ink,fontFamily:FF,fontSize:Math.round(15*K)},lineStyle:{color:C.muted,width:2,opacity:.7},emphasis:{focus:'adjacency'}},
  gauge:{startAngle:210,endAngle:-30,progress:{show:true,width:22,itemStyle:{color:C.blue}},axisLine:{lineStyle:{width:22,color:[[1,C.card]]}},axisTick:{show:false},splitLine:{show:false},axisLabel:{show:false},pointer:{show:false},anchor:{show:false},title:{color:C.muted,fontFamily:FF,fontSize:Math.round(16*K),offsetCenter:[0,'32%']},detail:{color:C.ink,fontFamily:FF,fontSize:Math.round(44*K),fontWeight:700,offsetCenter:[0,'-4%'],valueAnimation:true}}}}
function ecOpt(o,f){o=JSON.parse(JSON.stringify(o));const P=o.ptp||{},u=P.unit||'',S=[].concat(o.series||[]),cs=getComputedStyle(f),B=cs.getPropertyValue('--blue').trim(),SL=cs.getPropertyValue('--slate').trim(),INK=cs.getPropertyValue('--ink').trim(),pal=[B,SL,cjsA(B,.55),cjsA(SL,.5),cjsA(B,.3),cjsA(SL,.28)];delete o.ptp;if(RMc.matches)o.animation=false;
 S.forEach(s=>{const d=Array.isArray(s.data)?s.data:null;if(!d)return;if(s.type==='sankey'){const tg=new Set((s.links||[]).map(l=>l.target));d.forEach(n=>{if(n&&typeof n==='object'){n.itemStyle=n.itemStyle||{};n.itemStyle.color??=(tg.has(n.name)?SL:B)}})}
  if(/^(treemap|funnel|sunburst)$/.test(s.type))d.forEach((n,k)=>{if(n&&typeof n==='object'){const i=k%pal.length;n.itemStyle=n.itemStyle||{};n.itemStyle.color??=pal[i];n.label=n.label||{};n.label.color??=(i<3?'#fff':INK)}})});
 if(u){o.tooltip=o.tooltip||{};o.tooltip.valueFormatter??=(v=>cjsFmt(v,u));S.forEach(s=>{if(s.type==='gauge'){s.detail=s.detail||{};s.detail.formatter??=(v=>cjsFmt(v,u))}})}
 if(P.labels)S.forEach(s=>{if(s.type==='gauge')return;s.label={show:true,...(s.label||{})};s.label.formatter??=(p=>{const v=cjsFmt(Array.isArray(p.value)?p.value[p.value.length-1]:p.value,u);return s.type==='pie'?p.name+'\n'+(p.percent!=null?p.percent+'%':v):/^(sankey|treemap|sunburst|funnel|graph)$/.test(s.type)?p.name+'\n'+v:v})});
 return o}
function ecBuild(f){if(f._ec||f.querySelector('.cjs-fb'))return;const o=ecCfg(f);if(!o)return;if(o._err){f.insertAdjacentHTML('beforeend','<p class="cjs-fb note">차트 설정(JSON)에 오류가 있습니다</p>');return}
 if(!window.echarts){if(document.readyState==='complete')ecFallback(f,o,'차트 도구를 불러오지 못해(인터넷 연결 없음) 표로 표시합니다');return}
 if(!f.clientWidth||!f.clientHeight)return;
 let c=f.querySelector('.ec-c');if(!c){c=document.createElement('div');c.className='ec-c';c.setAttribute('role','img');c.setAttribute('aria-label',f.dataset.label||'차트');f.prepend(c)}
 try{f._ec=echarts.init(c,ecTheme(f),{renderer:'svg'});f._ec.setOption(ecOpt(o,f),true)}catch(e){console.warn('차트를 그리지 못했습니다',e);if(f._ec){f._ec.dispose();f._ec=null}c.remove();ecFallback(f,o,'차트 설정을 그리지 못해 표로 표시합니다')}}
const ecRO=window.ResizeObserver?new ResizeObserver(es=>es.forEach(e=>{const f=e.target;if(!f.clientWidth||!f.clientHeight)return;if(f._ec)f._ec.resize();else ecBuild(f)})):null;
function ecInit(){document.querySelectorAll('figure.ec').forEach(f=>{try{ecBuild(f)}catch(err){console.warn('차트를 그리지 못했습니다',err)}ecRO&&ecRO.observe(f)})}
function ecReplay(root){if(RMc.matches||!root)return;[root,...root.querySelectorAll('figure.ec')].filter(f=>f.matches&&f.matches('figure.ec')).forEach(f=>{if(!f._ec){ecBuild(f);return}const o=ecCfg(f);if(o&&!o._err){f._ec.clear();f._ec.setOption(ecOpt(o,f),true)}})}
if(document.readyState==='complete'){qrInit();ecInit()}else addEventListener('load',()=>{qrInit();ecInit()});
{const m=/^#p(\d+)(-present)?$/.exec(location.hash);show(m?+m[1]-1:0);if(m&&m[2]){autoP=true;setPresent(true)}}
```

## 검수 (건너뛰지 않는다)

**브라우저 자체 검수(어디서나 됨)** — 완성 파일 주소 끝에 `?check`를 붙여 열면(예: `deck.html?check`) 모든 쪽을 재서 오른쪽 위에 결과를 보여 준다. 문제 쪽은 빨간 테두리가 생기고, 목록을 누르면 그 쪽으로 간다. 찾는 것은 쪽·본문의 세로·가로 넘침과 쪽 밖·본문 영역 밖으로 나간 개체다. 브라우저 도구만 있는 환경에서는 파일을 열고 `deckCheck()`를 실행해 돌려받은 목록(`[{page, issues}]`)을 읽는다. 결과가 `[]`이어야 한다. 아래 파이썬 검수가 안 되는 환경(playwright 없음)에서는 이것으로 대신하고, 쪽별 화면을 눈으로 확인한다.

쪽은 높이(`--sh`) 고정이라 내용이 넘치면 잘리거나 바닥글과 겹친다. HTML을 저장한 뒤 매번 실행한다. 브라우저 자동화가 없으면 먼저 설치한다: `pip install playwright` 후 `playwright install chromium`(작업 환경의 일반 절차).

```python
from playwright.sync_api import sync_playwright
import pathlib
src=pathlib.Path('deck.html').resolve()
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1200,'height':900}); pg.goto(src.as_uri(),wait_until='networkidle'); pg.wait_for_timeout(1500)
    over=pg.evaluate('''()=>[...document.querySelectorAll('.sheet')].map((s,i)=>{const m=s.querySelector('main');return {page:i+1,sheetOver:s.scrollHeight>s.clientHeight+1,mainOver:m?m.scrollHeight>m.clientHeight+1:false}}).filter(r=>r.sheetOver||r.mainOver)''')
    print('overflow:',over)
    fill=pg.evaluate('''()=>[...document.querySelectorAll('.sheet')].map((s,i)=>{const m=s.querySelector('main');if(!m||!m.children.length||s.matches('.cover,.thanks,.divider,.agenda-page')||m.matches('.v-center,.v-spread')||m.querySelector('.statement'))return null;const r=m.getBoundingClientRect(),cs=[...m.children].map(c=>c.getBoundingClientRect()).filter(c=>c.height>0);if(!cs.length)return null;const f=(Math.max(...cs.map(c=>c.bottom))-Math.min(...cs.map(c=>c.top)))/r.height;return {page:i+1,fill:Math.round(f*100)}}).filter(r=>r&&(r.fill<60||r.fill>95))''')
    print('fill(60~95% 밖):',fill)
    dens=pg.evaluate('''()=>{const L={1:[100,2,0],2:[200,3,4],3:[350,4,7],4:[600,6,12]};return [...document.querySelectorAll('.sheet')].map((s,i)=>{const m=s.querySelector('main');if(!m||s.matches('.cover,.thanks,.divider,.agenda-page'))return null;const lv=+(s.dataset.density||document.getElementById('deck')?.dataset.density)||2,[c,bl,rw]=L[lv]||L[2],ch=m.innerText.replace(/\\s+/g,'').length,b=m.children.length,r=m.querySelectorAll('tbody tr').length;return (ch>c||b>bl||r>rw)?{page:i+1,level:lv,chars:ch+'/'+c,blocks:b+'/'+bl,rows:r+'/'+rw}:null}).filter(Boolean)}''')
    print('density(권장 분량보다 많음, 참고):',dens)
    for i,s in enumerate(pg.locator('.sheet').all()): s.screenshot(path=f'check-{i+1:02d}.png')   # 쪽별 확인용 이미지
    pg.emulate_media(media='print'); pg.pdf(path='deck.pdf',width='297mm',height='210mm',print_background=True)  # 선택한 크기의 --sw·--sh 값으로
    b.close()
```

- `fill(60~95% 밖):` 항목은 "레이아웃 설계 4"대로 고친다(60% 미만: `v-center`·`v-spread` → 더 큰 유형 → 쪽 합치기). `[]`가 목표다. 표지·목차·간지·감사 쪽, 핵심 메시지 쪽, `v-center`·`v-spread`로 여백을 고르게 나눈 쪽은 측정에서 빠진다.
- `density(권장 분량보다 많음, 참고):` 항목은 고칠 의무가 없다. `overflow`가 `[]`이면 그대로 두고, 사용자가 크게 보이기를 원한 덱이면 "콘텐츠 밀도"대로 단계를 올리거나 문장을 정리한다.
- `overflow:`가 `[]`이면 통과. 항목이 있으면 그 쪽을 줄인다: 문장 줄이기 → 항목 수 줄이기 → 표 행 줄이기 → 주석 삭제 → 쪽 나누기 순. 글자 크기·여백을 임의로 줄이지 않는다.
- `check-NN.png`를 열어 한 번 눈으로 본다: 글자 잘림, 카드 높이 불균형, 비어 있는 쪽 아래 절반, 표지·감사 쪽의 배경. 확인이 끝나면 `check-*.png`는 사용자에게 보내지 않는다(요청하면 `deck.pdf`만 전달).
- **브라우저 자동화를 쓸 수 없는 환경**이면 검수를 건너뛰지 말고 보수적으로 만든다: 표 행 4개 이하, 카드 설명 두 줄 이내, 쪽당 주요 블록 3개 이하, 주석 한 줄. 그리고 답변에 "자동 넘침 검사를 하지 못했으니 브라우저에서 인쇄 미리보기로 잘림을 확인해 달라"고 알린다.
- **흑백 인쇄 확인**: 인쇄 배포용이면 `check-NN.png` 몇 장을 흑백으로 바꿔 보고(`PIL.ImageOps.grayscale`) 확정·예상·진행중이 선 모양과 글자로 구별되는지 본다.
- **배포 파일 확인**: 최종 HTML을 새로 열어 한글 표시(UTF-8), 글꼴·이미지 로딩, 발표 보기·인쇄 미리보기에서 쪽이 겹치거나 잘리지 않는지 본다. 스크립트가 꺼진 환경에서도 본문 쪽이 겹치지 않아야 한다.

납품 전 체크리스트(모두 통과해야 전달한다):

- [ ] 처음 보는 청중도 배경과 발표 목적을 이해할 수 있다(제목만 이어 읽어도 흐름이 선다)
- [ ] 사업명·기관명·날짜·단위·인원·건수, 합계와 산식이 원자료와 맞는다(합계는 직접 계산해 검산)
- [ ] 기준일·기간·대상, 확인된 실적·전망·계획이 글자와 모양으로 구별된다. 추정치 쪽에 `note`가 있다
- [ ] 판단을 바꾸는 가정이나 집계 조건이 해당 수치 가까이에 있다
- [ ] 비교의 범위·눈금이 맞고, 공개 범위에 맞춘 내용과 필요한 출처가 들어 있다
- [ ] 목차 쪽이 있으면 표지에 섹션 안내가 없다
- [ ] 쪽별 밀도(글자 크기)가 사용자가 고른 쓰임과 맞고, 내용이 쪽을 넘치지 않는다(권장 분량 초과는 참고)
- [ ] 쪽 번호 `NN / 총쪽수`, 섹션 번호 순서, 표지 `cover-route`·목차 쪽의 섹션 이름과 쪽 범위가 맞고, 마무리가 발표 목적과 맞는다
- [ ] 강조가 쪽당 두세 곳 이내이고 빨강을 강조에 쓰지 않았다. 나란한 카드의 글 분량이 비슷하다
- [ ] 발표 효과·Chart.js·ECharts 차트·QR 코드는 사용자가 고르거나 요청한 것만 들어갔고, 차트 값·계산기 산식이 자료와 맞다
- [ ] QR 코드를 휴대폰으로 찍어 사용자가 준 주소가 열리는지 확인했고, QR 옆에 같은 주소 글자가 있다
- [ ] 자료에 없는 기관명·수치·날짜가 들어가지 않았다
- [ ] 최종 공유 파일을 열어 한글·글꼴·이미지·쪽·발표 기능을 확인했다

## 하지 않는 것

- "디자인 보기"·"스타일 모음"에 없는 색·글꼴, 그라디언트·이모지·장식 도형을 추가하지 않는다(표지 장면의 그림은 예외, 정해진 장면만).
- 배경과 상관없는 연출을 넣지 않는다(사용자가 고른 "모션"은 예외). 움직이는 배경은 표지(와 감사 쪽)에 한 종류뿐이다. 요소가 많은 움직임(물결선·궤도·연결망)은 "배경 효과 모음"대로 배경 그림과 어울릴 때만 쓴다. 같은 기관명·로고를 한 쪽에 두 번 넣지 않는다.
- 사진·로고를 인터넷에서 가져오지 않는다(인터넷에서 불러오는 것은 글꼴과 선택 기능인 Chart.js·ECharts뿐). 재단 로고는 `assets/`의 CI 파일, 그 밖의 사진·로고는 사용자가 준 파일만 쓴다.
- 자료에 없는 내용으로 쪽을 채우지 않는다. 쪽이 비면 쪽 수를 줄인다.
- 발표 스크립트·기획서 같은 별도 문서를 요청 없이 함께 만들지 않는다(모션·대본·연출을 요청하면 "대본과 연출"의 대본과 연출표는 만든다).
- 확인되지 않은 항목을 그럴듯한 값이나 자리표시(○○명, 추후 기입)로 채우지 않는다.