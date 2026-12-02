# ptp-deck (포항테크노파크 발표자료 스킬)

자료를 주고 "발표자료 만들어줘"라고 하면 비율·색·타이포그래피(서체 조합과 강도)·밀도를 보기로 묻고, HTML 디자인 시안 3안을 보여 준 뒤 고른 안으로 발표자료를 **단일 HTML 파일**로 만든다.
전체 화면 발표 보기, 편집 모드(글 서식·이동·크기·복제·삭제, 개체 효과·나타나는 순서·쪽 전환 지정), 인쇄/PDF를 지원한다.

## 설치
- Claude(웹·데스크톱): 설정 → 기능(Capabilities) → 스킬 → 스킬 업로드에서 이 zip을 올린다.
- Claude Code: `ptp-deck` 폴더를 `~/.claude/skills/`(개인) 또는 프로젝트의 `.claude/skills/`에 넣는다.

## 사용
"이 자료로 발표자료 제작해줘" + 파일 첨부. 결과 HTML을 브라우저로 열어 `발표 보기`(전체 화면) 또는 `편집 모드`를 쓴다.
`examples/sample-deck-edit-mode.html`은 완성 모습을 보여 주는 5쪽 샘플이다.
`examples/design-variants.html`은 디자인 시안 파일 예시다(같은 내용을 비율·색·글꼴·표지가 다른 3안으로, 수치는 가상).
`examples/effects-demo.html`은 발표 효과 예시다(자동 연출·순차 등장·숫자 올라가기·호버 강조·상세 패널·참여형 계산기·타이머 쪽).
글꼴은 무료 웹폰트(프리텐다드 기본, SUIT·G마켓 산스·페이퍼로지·본고딕·명조·IBM Plex)를 쓰고, 인터넷이 없으면 맑은 고딕으로 보인다.
`examples/charts-demo.html`은 Chart.js 차트 12종 예시다(인터넷 연결 필요, 없으면 표로 표시).
`examples/echarts-qr-demo.html`은 ECharts 차트(생키·게이지·트리맵·히트맵·깔때기·관계도)와 QR 코드 예시다(차트는 인터넷 연결 필요, QR 코드는 인터넷 없이도 그려짐).
`examples/motion-demo.html`은 대본에서 연출을 자동으로 붙인 모션 예시다(12쪽, 수치는 가상). 대본은 `examples/motion-demo-script.md`.
`examples/style-gallery.html`은 getdesign.md 스타일 86종을 한눈에 보는 갤러리다(검색·성격별 보기, 수치는 가상, 글꼴은 인터넷 연결 필요).
`examples/layout-catalog.html`은 표지 3종(기본형·간결형·띠형), 목차 쪽, 추가 쪽 유형(P~Z), 밀도 단계 표시 예시다(수치는 가상).

## 구성
- SKILL.md: 스킬 본문(CSS·JS·쪽 유형·밀도 기준·검수 절차)
- assets/: 재단 CI 로고(가로형 한글·한영·영문 약식, 세로형 한영 공식, 심볼, 각 흰색판). 압축을 풀 때 SKILL.md와 같은 폴더 구조를 유지해야 로고가 들어간다. assets/vendor/qrcode.js는 QR 코드 도구(qrcode-generator, MIT)
- assets/extras/: 표지 배경 효과 모음(물결선·궤도·연결망, 보관용 — 배경 그림과 어울릴 때만 사용)
- assets/styles/: getdesign.md 스타일 86종(themes.json), 공통 CSS(style-layer.css), 변환 기준표(curation.tsv), 원본 라이선스(MIT)
- assets/motion/: 모션 엔진(motion.js·motion.css)
- scripts/deck_motion.py: 모션 넣기·빼기 도구
- scripts/deck_direct.py: 대본을 읽어 쪽·개체에 연출을 자동으로 붙이는 도구
- scripts/deck_style.py: 스타일 찾기·입히기·변환 도구(Python 표준 기능만 사용)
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
기관 서식·디자인·출처 표시·공개 범위 =
```
비워 둔 디자인 항목(비율·색·글꼴·밀도)은 보기로 묻고 시안으로 비교하게 한다. "바로 만들어"라고 하면 시안 없이 기본값으로 만든다.
