# ptp-deck (포항테크노파크 발표자료 스킬)

자료를 주고 "발표자료 만들어줘"라고 하면 비율·색·타이포그래피(서체 조합과 강도)·밀도를 보기로 묻고, 디자인 언어가 서로 다른 HTML 시안 3~4안을 보여 준 뒤 고른 안으로 발표자료를 **단일 HTML 파일**로 만든다.
쪽을 그리기 전에 **컨셉 카드**(컨셉 한 줄·청중이 얻는 것·모티프·색 역할·움직임·말투)를 정하고, 쪽 구성·색·꾸미기·움직임·발표 스크립트를 모두 그 한 줄에서 끌어낸다.
발표형 자료는 쪽마다 **발표 스크립트**(붙잡는 첫 문단·내용·다음 쪽으로 건너가는 끝 문장, 공식 행사의 교양 있는 구어체)를 HTML 안에 넣고, 보조 모니터가 있으면 **발표자 도구**(지금·다음 쪽, 숨 단위로 줄바꿈한 큰 스크립트, 시간·빠름/늦음, 스크립트 고치기·저장)를 쓸 수 있다.
전체 화면 발표 보기, 편집 모드(글 서식·이동·크기·복제·삭제, 개체 효과·나타나는 순서·쪽 전환 지정), 인쇄/PDF를 지원한다.

## 설치
- Claude(웹·데스크톱): 설정 → 기능(Capabilities) → 스킬 → 스킬 업로드에서 이 zip을 올린다.
- Claude Code: `ptp-deck` 폴더를 `~/.claude/skills/`(개인) 또는 프로젝트의 `.claude/skills/`에 넣는다.

## 사용
"이 자료로 발표자료 제작해줘" + 파일 첨부. 결과 HTML을 브라우저로 열어 `발표 보기`(전체 화면) 또는 `편집 모드`를 쓴다.
`examples/sample-deck-edit-mode.html`은 완성 모습을 보여 주는 5쪽 샘플이다.
`examples/skill-guide-deck.html`은 컨셉 카드·이야기 역할·장면 부품·발표 스크립트를 모두 쓴 31쪽 16:9 시네마틱 다크 예시다(N 발표자 도구(보조 모니터 연결 시), L 레이저 포인터, 주소 끝 `?plan` 기획 점검).
`examples/design-variants.html`은 디자인 시안 파일 예시다(업무 스킬 안내 자료를 에디토리얼·시네마틱 다크·벤토 카드·공공 정책형 4가지 디자인 언어로, ‘연출 미리보기’로 움직임 확인). `examples/language-skins.html`은 같은 기본 쪽 유형(지표 카드·세로 막대·단계)을 7가지 디자인 언어가 각자 모양으로 입은 모습이다(언어 겉옷).
`examples/effects-demo.html`은 발표 효과 예시다(자동 연출·순차 등장·숫자 올라가기·호버 강조·상세 패널·참여형 계산기·타이머 쪽).
글꼴은 무료 웹폰트(프리텐다드 기본, SUIT·G마켓 산스·페이퍼로지·본고딕·명조·IBM Plex)를 쓰고, 인터넷이 없으면 맑은 고딕으로 보인다.
`examples/charts-demo.html`은 Chart.js 차트 12종 예시다(인터넷 연결 필요, 없으면 표로 표시).
`examples/echarts-qr-demo.html`은 ECharts 차트(생키·게이지·트리맵·히트맵·깔때기·관계도)와 QR 코드 예시다(차트는 인터넷 연결 필요, QR 코드는 인터넷 없이도 그려짐).
`examples/motion-demo.html`은 대본에서 연출을 자동으로 붙인 모션 예시다(12쪽, 수치는 가상). 대본은 `examples/motion-demo-script.md`.
`examples/style-gallery.html`은 getdesign.md 스타일 85종을 한눈에 보는 갤러리다(검색·성격별 보기, 수치는 가상, 글꼴은 인터넷 연결 필요).
`examples/layout-catalog.html`은 표지 3종(기본형·간결형·띠형), 목차 쪽, 추가 쪽 유형(P~Z), 밀도 단계 표시 예시다(수치는 가상).

## 구성
- SKILL.md: 스킬 본문(CSS·JS·쪽 유형·밀도 기준·검수 절차)
- assets/: 재단 CI 로고(가로형 한글·한영·영문 약식, 세로형 한영 공식, 심볼, 각 흰색판). 압축을 풀 때 SKILL.md와 같은 폴더 구조를 유지해야 로고가 들어간다. assets/vendor/qrcode.js는 QR 코드 도구(qrcode-generator, MIT)
- assets/extras/: 디자인 언어 CSS 팩(languages.css, 7종 — 컨셉 4종으로 묶어 고르고, 자산뱅크 배치에도 겉옷을 입힌다), 모션 키트(motion-kit.css·js: 개체 연출·격자 재배치·이어지는 쪽 전환·빠르기), 장면 부품(scenes.css: 비교·계단 길·화면 모형·터미널·대화·문서 해부·순환·버전·게시판 등), 스토리 키트(story-kit.js: 컨셉 카드·이야기 역할·`?plan` 기획 점검), 발표 스크립트·발표자 도구(presenter.js), 배경 루프(bg-loop.css·js: 연결망·별 비행·물결선·궤도·빛 먼지·원근 격자·데이터 흐름·파문·오로라·코드 비·빛망울 11종, 효과 전체는 examples/bg-loop-gallery.html), 표지 배경 효과 모음(cover-motifs, 보관용), 레이아웃 자산뱅크 모양(layouts.css·visuals.css: ly-* 뼈대·배치)
- references/: 기획 사전(planning.md: 컨셉 카드·이야기 곡선·기획 설계표·구성 원리·색 역할·모티프·움직임 동사), 장면 부품(scenes.md), 발표 스크립트와 발표자 도구(presenter.md), 디자인 언어 카탈로그(design-languages.md), 모션 사전(motion.md). 디자인 언어·기획 규칙은 noneppt 포트폴리오·prompt-motion·lewislulu/html-ppt-skill(MIT)·zarazhangrui/frontend-slides를 참고해 이 스킬에 맞게 새로 썼다
- assets/styles/: getdesign.md 스타일 85종(themes.json), 공통 CSS(style-layer.css), 변환 기준표(curation.tsv), 원본 라이선스(MIT)
- assets/motion/: 모션 엔진(motion.js·motion.css)
- scripts/deck_motion.py: 모션 넣기·빼기 도구
- scripts/deck_direct.py: 대본을 읽어 쪽·개체에 연출을 자동으로 붙이는 도구
- scripts/deck_style.py: 스타일 찾기·입히기·변환 도구(Python 표준 기능만 사용)
- scripts/deck_pick.py: 자료를 읽어 시안 조합(언어·색·타이포·밀도·비율, A4 세로·9:16 세로 포함)을 뽑는 도구
- scripts/deck_layout.py: 레이아웃 자산뱅크(assets/layouts/bank.html, 뼈대 7가지 × 배치 33가지) 도구. 후보 고르기·내용 채우기·모음 화면(examples/layout-bank.html)
- scripts/deck_pptx.py: 완성 HTML → 파워포인트(.pptx). 글은 고칠 수 있는 텍스트 상자, 사진·차트·도식은 그림, 카드·선은 슬라이드 배경, 대본은 노트, 쪽 전환은 PPT 전환. 표준 OOXML로 직접 써서 추가 설치 없음(playwright만)
- assets/visuals.json · scripts/deck_visual.py: 비주얼 소재 10종(코드로 그리는 타이포·도형·선·색면·데이터 그래픽, Gemini·사진으로 넣는 실사·평면·등각·무광 입체·캐릭터 2D/3D). 고르기·그리기·프롬프트·넣기·미리보기(examples/visuals.html)
- assets/concepts.json: 컨셉 4종(보고형·잡지형·무대형·타일형) = 디자인 언어 + 즐겨 쓰는 뼈대·배치. deck_pick.py·deck_layout.py가 읽는다. 미리보기 examples/concepts.html(`deck_layout.py concepts`)
- scripts/deck_effects.py: 고른 시안의 실제 쪽으로 쪽 전환(T1~T6)·등장 연출(E1~E4)·배경 효과(B0~B11)를 나란히 보여 주는 효과 미리보기 도구
- examples/: 샘플 덱(5쪽, 간결형 표지)과 쪽 유형 예시(15쪽, 표지 3종·목차·P~Z), 디자인 시안 예시(3안), 발표 효과 예시, Chart.js 차트 예시, ECharts·QR 코드 예시

## 요청 양식 (복사해서 쓰기)

```text
첨부한 기본자료로 발표자료 제작해줘.

사업 또는 주제 =
발표 유형과 목적 =
청중과 발표 후 필요한 판단·행동 =
기준일과 집계기간 =
반드시 포함할 내용과 강조할 메시지 =
사용할 자료와 자료 간 우선순위 =
크기(A4·16:9)·색·서체·타이포그래피 강도·발표시간·쪽수 =
컨셉이나 핵심 은유(있으면) =
발표 스크립트·발표자 도구(듀얼 모니터) 필요 여부 =
기관 서식·디자인·출처 표시·공개 범위 =
```
비워 둔 디자인 항목(비율·색·글꼴·밀도)은 보기로 묻고 시안으로 비교하게 한다. "바로 만들어"라고 하면 시안 없이 기본값으로 만든다.
