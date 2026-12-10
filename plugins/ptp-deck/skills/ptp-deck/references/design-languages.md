# 디자인 언어 카탈로그

시안은 색만 바꾼 같은 틀이 아니라 **디자인 언어**가 다른 안으로 만든다. 디자인 언어는 쪽의 짜임(배치 문법), 바탕, 대표 기술, 움직임을 한 묶음으로 정한 것이다. CSS는 `assets/extras/languages.css`, 움직임은 `assets/extras/motion-kit.css`·`motion-kit.js`(references/motion.md)에 있다.

- 쪽(`section.sheet`)에 언어 클래스 하나를 준다. 예 `<section class="sheet lg-edit">`
- 한 덱에는 언어 하나만 쓴다. 쪽마다 바꾸지 않는다.
- 색·서체는 SKILL.md "디자인 보기"의 표 값만 쓴다. 언어 CSS는 `--blue`·`--accent`·`--accent-ink`·`--sky`·`--pale`·`--line-card`만 읽는다.
- 아래 마크업은 뼈대다. 글·수치는 자료에서만 가져온다.
- 참고한 것: noneppt.co.kr 포트폴리오(공공기관 보고서 짜임), prompt-motion.com(한 장면이 다음 장면을 만드는 연출), lewislulu/html-ppt-skill(MIT, 토큰으로 테마를 갈아 끼우는 구조와 레이아웃 분류). 코드는 이 스킬에 맞게 새로 썼다.

## 컨셉 4종 (시안은 컨셉으로 고른다)

언어 7가지를 따로 고르면 겉보기가 비슷한 안이 나왔다(에디토리얼과 스위스, 정책형과 대시보드는 쪽 골격이 거의 같다). 그래서 시안은 **컨셉 4종** 가운데서 서로 다른 셋을 고르고, 컨셉 안에서 언어 하나를 고른다. 정의는 `assets/concepts.json`(뽑기·배치 도구가 함께 읽는다), 모습은 `examples/concepts.html`.

| 컨셉 | 언어 | 바탕 | 즐겨 쓰는 뼈대(레이아웃 자산뱅크) | 대표 배치 | 기본 타이포·밀도 | 어울리는 자료 |
|---|---|---|---|---|---|---|
| 보고형 | 공공 정책형 · 대시보드 | 밝음·회색 판 | 제목 위 · 머리 띠 · 색 띠 단 · 왼쪽 제목 단 | 머리 띠 숫자 카드 · 숫자 띠 · 표 + 해설 · 막대 순위 · 막대 일정 | 표준 · 2~3 | 성과·중간보고, 정책·예산, 현장방문 |
| 잡지형 | 에디토리얼 · 스위스 타이포 | 밝음 | 왼쪽 제목 단 · 아래 제목 · 가운데 · 반쪽 그림 | 아래 제목 큰 숫자 · 인용 · 큰 번호 목록 · 엇갈린 줄 | 적극 · 1~2 | 기획·제안, 교육, 사업 소개 |
| 무대형 | 시네마틱 다크 | 어두움 | 가운데 · 제목 위 · 아래 제목 · 반쪽 그림 | 큰 숫자 · 인용 · 두 원 · 순환 · 모임 · 여정 길 | 적극 · 1 | 행사·홍보·모집, 비전 선포 |
| 타일형 | 벤토 카드 | 회색 판 | 제목 위 · 머리 띠 · 반쪽 그림 | 벤토 숫자 · 네 칸 · 달성 고리 · 확인 목록 · 갈래 | 표준 · 2 | 교육·안내, 모집, 서비스 설명 |

- 컨셉 = 쪽 문법(언어) + 뼈대·배치 + 바탕 + 기본 타이포·밀도. **색·글꼴·밀도 값은 안마다 따로** 뽑는다(`deck_pick.py`, 색 표 7가지 또는 `--styles`로 getdesign 85종).
- 한 시안에 같은 컨셉의 두 언어를 함께 두지 않는다.
- 여정형(`lg-journey`)은 컨셉에서 빠졌다. 단계·여정을 보여 주는 힘은 자산뱅크의 `journey-route`(여정 길) 배치로 옮겨 어느 컨셉에서나 쓴다. 사용자가 여정형을 이름으로 원하면 `--fix lang=lg-journey`로 그대로 쓴다.
- 자산뱅크 배치(`ly-*`)에도 언어 겉옷이 입혀진다(`languages.css` 9절): 정책형은 흰 판 + 위 굵은 띠, 에디토리얼은 먹선, 시네마틱은 반투명 판과 포인트 색, 벤토는 둥근 흰 타일, 대시보드는 가는 선 패널, 스위스는 굵은 위 선.

## 한눈에 보기

| 언어 | 클래스 | 바탕 | 배치 문법 | 대표 기술 | 어울리는 발표 |
|---|---|---|---|---|---|
| 공공 정책형 | `lg-policy` | 밝음 + 색 띠 | 머리 띠 → 핵심 캡슐 → 가운데 도식 → 요약 띠 | 원 그림 튀어나오기(spring) · 띠 닦아내기 · 원형 펼침 | 정책·사업 설명, 중간·성과 보고, 심사 |
| 에디토리얼 | `lg-edit` | 흰 바탕 | 비대칭 2단, 거대한 숫자, 가는 선과 여백 | 글줄 가림막 상승 · SVG 윤곽 그리기 · 글자 색 채움 | 교육·안내, 대외 소개, 기획 제안 |
| 시네마틱 다크 | `lg-cine` | 어두움 | 쪽마다 가운데 오브젝트 하나, 제목은 가운데 | CSS 3D 원근 무대 · 초점 맞추기 · @property 게이지 | 행사·발표회, 홍보, 비전 선포 |
| 벤토 카드 | `lg-bento` | 연회색 | 크기가 다른 둥근 타일, 쪽마다 배치가 바뀜 | Grid 재배치 + FLIP · 컨테이너 쿼리 | 워크숍·교육, 서비스 소개, 여러 항목 비교 |
| 대시보드 | `lg-dash` | 연한 바탕 + 흰 판 | 지표 타일 줄 → 게이지·막대 패널 | 막대 차오르기 · 게이지 · 숫자 올라가기 | 실적·성과 보고, 정례 회의 |
| 스위스 타이포 | `lg-swiss` | 흰 바탕 | 극단적 크기 대비, 굵은 선, 색 하나 | 선 그리기 · 글줄 가림막 · 글자 색 채움 | 격식 있는 보고, 결정 요청, 짧은 핵심 발표 |
| 여정형 | `lg-journey` | 흰 바탕 | 가로 길 위의 마디, 지금 마디가 커짐 | 쪽 사이 개체 이어 변하기(View Transitions) · 장면 덮고 모으기 | 단계 안내(설치·신청 절차), 로드맵, 연차 계획 |

## 컨셉 안에서 언어를 고르는 법(참고)

- 기본 3안, 사용자가 비교를 원하거나 열린 항목이 많으면 4안까지.
- 세 안(네 안)은 아래 네 축이 **모두** 서로 달라야 한다. 축소 화면으로 나란히 봤을 때 배치 골격만으로 구별되게 한다.
  1. 배치 문법(위 표의 "배치 문법" 열이 겹치지 않게)
  2. 바탕(밝음·어두움·회색 판 가운데 적어도 둘)
  3. 대표 기술(같은 기술을 두 안의 대표로 쓰지 않는다)
  4. 표지 구성(색 면 + 제목 상자 / 비대칭 타이포 / 가운데 무대 / 타일 조합 등)
- 조합은 `scripts/deck_pick.py`가 아래 표의 맞음 정도·청중·자료 모양으로 점수를 매겨 가중 무작위로 뽑는다(A안이 늘 표의 첫 언어는 아니다). 코드 실행이 안 될 때만 아래 표의 A안을 첫 안으로 두고, 앞서 낸 시안과 겹치지 않게 나머지를 고른다.

| 발표 유형 | A안 | 나머지 후보 |
|---|---|---|
| 정책·의사결정·예산, 심사 | 공공 정책형 | 스위스 타이포 · 대시보드 · 에디토리얼 |
| 성과·중간 보고, 정례 회의 | 대시보드 | 공공 정책형 · 스위스 타이포 · 벤토 카드 |
| 교육·워크숍, 사용 안내 | 에디토리얼 | 벤토 카드 · 여정형 · 시네마틱 다크 |
| 행사 안내·홍보·모집, 발표회 | 시네마틱 다크 | 에디토리얼 · 벤토 카드 · 공공 정책형 |
| 기획·제안·공모, 협력 제안 | 에디토리얼 | 공공 정책형 · 시네마틱 다크 · 여정형 |
| 현장방문·점검 | 공공 정책형 | 대시보드 · 벤토 카드 |

- 색은 SKILL.md "디자인 시안"의 규칙(안마다 다른 계열, 포인트 색도 겹치지 않게)을 그대로 따른다. 언어와 잘 맞는 색: 시네마틱 다크 → 남색 + 골드 또는 차콜 + 하늘, 공공 정책형 → 포항TP 파랑·청록, 에디토리얼 → 보라 + 민트, 벤토 → 차콜 + 하늘, 대시보드 → 포항TP 파랑, 스위스 → 차콜(색 하나), 여정형 → 숲 초록·청록.
- 타이포그래피 강도가 열려 있으면 언어에 맞춘다: 시네마틱·에디토리얼·스위스 → 적극, 공공 정책형·대시보드 → 표준, 명조 제목은 에디토리얼·스위스에만.

## 1. 공공 정책형 `lg-policy`

- 짜임: 위 색 띠(섹션 번호·이름·쪽 맥락) → 가운데 정렬 결론 제목 → 핵심 메시지 캡슐 → 가운데 도식 → 아래 요약 띠.
- 도식 셋 중 하나: 아이콘 원 줄(`pl-icons`, 3~5개) · 쉐브론 단계(`pl-chev`, 4~6단계) · 순환도(`pl-cycle`, 둘레 3~6칸).
- 표지: 왼쪽 색 면(사선) 위 제목 상자, 오른쪽 그림 자리(SVG 동심원·사용자 사진), 아래 흰 띠에 로고.
- 움직임: 띠 `wipe` → 제목 `mask` → 캡슐 `rise` → 원 `pop`(spring) → 요약 띠 `wipe`.

```html
<section class="sheet lg-policy"><div class="pl-band" data-mo="wipe"><b>01</b><span>섹션 이름</span><em>쪽 맥락</em></div>
<h2 data-mo="mask">결론 한 문장 <em style="color:var(--blue)">핵심어</em></h2>
<p class="pl-capsule" data-mo="rise">핵심 메시지 한 줄</p>
<main><div class="pl-icons"><div class="pl-icon"><i data-mo="pop">요청</i><strong>제목</strong><p>설명 두 줄</p></div><div class="pl-icon key"><i data-mo="pop">핵심</i>…</div>…</div></main>
<div class="pl-sum" data-mo="wipe"><b>요약</b>한 줄 요약</div><footer>…</footer></section>
```

- 쉐브론: `<div class="pl-chev"><div data-mo="rise"><b>1단계</b><span>제목</span></div>…<div class="key">…</div></div>`
- 순환도: `<div class="pl-cycle" style="--n:4"><div class="core">가운데</div><div class="node" style="--a:0" data-mo="pop">칸</div>…</div>`
- 표지: `<section class="sheet lg-policy pl-cover"><div class="pl-cover-art" data-mo="iris">SVG</div><div class="pl-face" data-mo="wipe"></div><div class="pl-title"><span class="k">분류</span><h1 data-mo="mask">제목</h1><p>부제</p></div><div class="pl-strip"><span>자료 이름</span><img class="logo" …></div></section>`

## 2. 에디토리얼 `lg-edit`

- 짜임: 잡지처럼 비대칭 2단(왼쪽 질문·결론, 오른쪽 근거). 수치 쪽은 왼쪽에 거대한 숫자 하나, 오른쪽에 분류 표.
- 표지: 위 가는 선과 분류, 왼쪽 큰 제목(줄마다 `.ln`), 오른쪽 목차(`ed-index`), 오른쪽 아래 로고.
- 움직임: 제목 줄마다 `mask`, 핵심어 `fill`, 목록 `rise`, 세로선 `rule-y`, 큰 숫자 SVG `draw`.

```html
<section class="sheet lg-edit ed-cover"><div class="ed-top"><span>분류</span><span>대상</span></div>
<div class="ed-body"><div><span class="ed-tag">자료 이름</span><h1><span class="ln" data-mo="mask">첫 줄</span><span class="ln" data-mo="mask"><em data-mo="fill" style="--mo-d:700ms">핵심어</em></span></h1></div>
<ol class="ed-index"><li data-mo="rise"><b>01</b>섹션</li>…</ol></div><div class="ed-foot"><img class="logo" …></div></section>

<main class="ed-split"><div class="ed-q"><span class="k">Q.</span><h2 data-mo="mask">질문형 제목</h2><p data-mo="rise">답 한 줄 <em>핵심어</em></p></div>
<div class="ed-tree"><i class="rail" data-mo="rule-y"></i><div class="root">묶음 이름</div><div class="row" data-mo="rise"><code>항목</code><span><b>뜻</b>설명</span></div>…</div></main>

<main class="ed-stat"><div class="ed-big"><svg class="ed-num" viewBox="0 0 300 215" role="img" aria-label="11" data-mo="draw"><text x="-6" y="200">11</text></svg><small>무엇의 수</small></div>
<div><div class="ed-cats"><div class="ed-cat" data-mo="rise"><strong>분류</strong><span class="n">2</span><p>내역</p></div>…</div><p class="ed-note">기준·출처</p></div></main>
```

- 큰 숫자는 두 자리까지(세 자리면 `font-size`를 줄이지 말고 `viewBox` 너비를 늘린다).

## 3. 시네마틱 다크 `lg-cine`

- 짜임: 짙은 무대(주색의 방사형 명암) 위 가운데 오브젝트 하나. 제목은 가운데, 위 분류·맥락 한 줄.
- 오브젝트 예: 3D로 눕힌 폴더와 그 위의 파일 카드(`cn-stage`>`cn-folder`>`cn-file`), 원형 게이지(`cn-ring`), 사용자 사진 한 장.
- 표지: 가로 금색 선과 빛 한 점, 왼쪽 큰 제목, 아래 흰색 로고.
- 움직임: 제목 `focus`(흐림→선명, 이 언어에서만), 폴더 `dolly`(카메라가 다가감), 파일 `lift`(떠오름), 게이지 `gauge`, 선 `wipe`.
- 3D는 원근 무대 하나까지. 뒤집기·회전 전환은 쓰지 않는다.

```html
<section class="sheet lg-cine"><div class="cn-head"><span class="k">01 · 섹션</span><span>쪽 맥락</span></div>
<h2 data-mo="focus">결론 <em>핵심어</em></h2>
<main><div class="cn-stage"><div class="cn-folder" data-tab="폴더 이름/" data-mo="dolly"><div class="cn-files"><div class="cn-file" data-mo="lift" style="--mo-d:700ms"><code>파일</code><p>설명</p></div><div class="cn-file key" data-mo="lift" style="--mo-d:700ms">…</div></div></div></div></main><footer>…</footer></section>

<div class="cn-stat"><div class="cn-legend">…</div><div class="cn-ring" data-mo="gauge" style="--a1:65deg;--a2:196deg"><i class="arc"></i><div class="c"><strong>11</strong><span>단위</span></div></div><div class="cn-pills">…</div></div>
```

- 게이지 구간: `--a1`·`--a2`는 누적 각도(값 ÷ 합계 × 360deg). 자료 값으로 계산한다.
- **쪽 문법 완비.** 표지(`cn-cover`) · 간지(`cn-div`: 큰 번호 + 진행 띠 `cn-prog`, `data-transition="flood"`) · 정점 문장(`cn-say`: 흐린 반대편 `.dim` + 포인트 색 `em`) · 본문(흰 판 `cn-file`, 장면 부품 `sc-*`) · 닫기 쪽까지 이 언어 안에서 끝낸다. 마크업 예는 `references/scenes.md` 끝.
- 시그니처 처리: 금색 가로선과 제목 핵심어의 포인트 색. 덱 전체에서 이 둘만 반복한다.

## 4. 벤토 카드 `lg-bento`

- 짜임: 연회색 판 위 크기가 다른 둥근 타일. 큰 짙은 타일 하나가 결론, 나머지가 근거. 쪽마다 격자 모양을 바꾼다(`bn-c` 표지, `bn-1` 핵심, `bn-2` 수치).
- 움직임: 타일 `rise`(80~110ms 간격), 수치 쪽은 `data-regrid="f1 f2 f3"`로 타일을 하나씩 넓혀 짚는다(FLIP). 넓어진 타일은 컨테이너 쿼리로 글이 커지고 2단이 된다.

```html
<main><div class="bn bn-2" data-regrid="f1 f2 f3"><div class="tile dark t1" data-mo="rise"><strong>11</strong><h2>결론</h2></div>
<div class="tile bn-cat" data-focus="f1" data-mo="rise"><h3>분류</h3><span class="n">2</span><ul><li>항목</li></ul></div>…
<div class="tile foot" data-mo="rise"><b>설치 묶음</b><span>…</span></div></div></main>
```

## 5. 대시보드 `lg-dash`

- 짜임: 위 지표 타일 줄(3~5개, 하나만 `key`) → 아래 패널 둘(게이지 + 막대).
- 움직임: 지표 숫자 `data-count`(덱 기능), 막대 `bar`, 게이지 `gauge`.

```html
<section class="sheet lg-dash"><header>…</header><h2>결론 한 문장</h2>
<main><div class="ds-kpis" style="--n:4"><div class="ds-kpi key" data-mo="rise"><span>지표명</span><strong data-count>261<small>명</small></strong></div>…</div>
<div class="ds-row"><div class="ds-panel"><h3>달성률</h3><div class="ds-gauge" data-mo="gauge" style="--v:.87"><i class="arc"></i><div class="c"><strong>87%</strong><span>261 / 300명</span></div></div></div>
<div class="ds-panel"><h3>분야별</h3><div class="ds-bars"><div class="ds-bar"><span>분야</span><div class="track"><div class="fill" data-mo="bar" style="--v:.62"></div></div><b>62</b></div>…</div></div></div></main><footer>…</footer></section>
```

- `--v`는 0~1 비율. 막대 길이는 같은 눈금(최댓값 기준)으로 맞춘다.

## 6. 스위스 타이포 `lg-swiss`

- 짜임: 굵은 검정 선(`sw-rule`) 아래 왼쪽 정렬 큰 제목, 아래 번호 붙은 단(`sw-cols`). 색은 주색 하나만 핵심에.
- 표지: 아주 큰 제목(70pt) 두세 줄, 아래 선과 정보 줄.
- 움직임: 선 `rule`, 제목 `mask`, 숫자 `fill`, 단 `rise`.

```html
<section class="sheet lg-swiss"><header>…</header><div class="sw-rule" data-mo="rule"></div>
<h2 data-mo="mask">결론 한 문장 <em>핵심어</em></h2>
<main><div class="sw-cols" style="--n:3"><div class="sw-col key" data-mo="rise"><b>01</b><strong>요점</strong><p>근거</p></div>…</div></main><footer>…</footer></section>

<div class="sw-hero"><span class="sw-num" data-mo="fill">87%</span><div class="sw-cols" style="--n:1">…</div></div>
```

## 7. 여정형 `lg-journey`

- 짜임: 쪽 위에 가로 길(`jr-path`)과 마디. 지금 단계 마디가 커지고 지난 마디는 채워진다. 아래 카드 2개로 그 단계의 할 일.
- 표지: 오른쪽 큰 원(`orb`)이 다음 쪽 첫 마디로 이어서 변한다(`data-morph`).
- 움직임: 쪽 전환 `data-transition="morph"`(같은 `data-morph` 개체가 이어 변함), 길 `rule`, 마디 `pop`. 섹션이 바뀌는 쪽은 `flood`.

```html
<section class="sheet lg-journey jr-cover" data-transition="morph"><img class="logo" …><h1>제목 <em>핵심어</em></h1><p class="sub">부제</p><i class="orb" data-morph="step"></i>
<div class="jr-path"><i class="track"></i><div class="jr-node"><i>1</i>설치</div>…</div></section>

<section class="sheet lg-journey" data-transition="morph"><header>…</header>
<div class="jr-path" style="--at:33%"><i class="track"></i><i class="past" data-mo="rule"></i><div class="jr-node done"><i>1</i>이해</div><div class="jr-node on"><i data-morph="step">2</i>설치</div><div class="jr-node"><i>3</i>사용</div><div class="jr-node"><i>4</i>나누기</div></div>
<h2>결론 한 문장</h2><main><div class="jr-card key" data-mo="rise"><b>할 일</b><strong>…</strong><p>…</p></div><div class="jr-card" data-mo="rise">…</div></main><footer>…</footer></section>
```

- `--at`은 지난 길의 비율(지금 마디 위치). 마디가 4개면 0% · 33% · 67% · 100%.

## 언어 겉옷 — 기본 쪽 유형도 언어 모양으로

- 언어 쪽(`section.sheet.lg-…`) 안에 SKILL.md "쪽 유형 카탈로그"의 기본 마크업을 그대로 쓰면 `languages.css` 8절이 카드·띠·표·숫자·막대·번호를 그 언어 모양으로 바꾼다. 언어를 골라도 26가지 쪽 유형을 모두 쓸 수 있다.
- 언어의 본문 배치(가운데 무대·가로 한 줄·두 칸)는 그 언어 전용 부품이 본문 바로 아래 있을 때만 걸린다. 기본 쪽 유형은 기본 배치 그대로다.
- 쪽 유형은 내용이 고른다(SKILL.md "레이아웃 설계 6"). 전용 부품은 내용이 꼭 맞는 쪽(정점·수치 하나·단계 길)에만 쓰고, 나머지는 기본 쪽 유형으로 덱의 배치를 다양하게 한다.

| 언어 | 카드 | 띠·메모 | 표 머리행 | 숫자·막대 | 번호 |
|---|---|---|---|---|---|
| 공공 정책형 | 흰 카드, 위 굵은 색 띠 | 캡슐(알약 모양) | 주색 면 + 흰 글자 | 주색 | 채운 원 |
| 에디토리얼 | 상자 없음, 위 가는 먹선 | 위아래 먹선, 메모는 기울임 | 면 없음 + 먹선 | 가늘고 큰 숫자, 먹색 막대 | 가는 포인트 색 숫자 |
| 시네마틱 다크 | 반투명 판, 밝은 글자 | 반투명 띠 | 옅은 면 + 포인트 밑줄 | 흰 숫자, 포인트 색 막대 | 포인트 색 |
| 벤토 카드 | 둥근 흰 타일(테두리 없음) | 흰 타일 | 면 없음 + 가는 선 | 둥근 막대 | 알약 |
| 대시보드 | 흰 패널 + 가는 선 | 흰 패널 | 옅은 면 | 고정폭 주색 숫자 | 작은 사각 꼬리표 |
| 스위스 타이포 | 상자 없음, 위 굵은 먹선 | 위아래 굵은 선 | 면 없음 + 굵은 먹선 | 제목 서체 숫자, 먹색 막대(첫 막대만 주색) | 제목 서체 주색 숫자 |
| 여정형 | 둥근 카드 | 옅은 면 | 면 없음 + 포인트 색 글자 | 둥근 막대 | 테두리 원(마디) |

- 결론 카드(`metric primary`·`summary-key`·`org-top`)는 언어마다 한 가지 강조 방식으로 바뀐다: 정책·벤토·대시보드는 짙은 면, 에디토리얼·스위스는 주색 위 선, 시네마틱은 포인트 색 면, 여정형은 옅은 면 + 주색 테두리.
- 스위스는 전용 부품이 없는 쪽의 제목을 36pt로 줄인다(50pt는 `sw-` 부품 쪽만).

## 언어와 밀도

- 언어 부품의 읽는 글자(24pt 이하: 라벨·본문·단 제목)는 밀도 배율(`--k`)을 따른다. 발표형(1)이면 커지고 배포형(4)이면 작아진다.
- 표지(`*-cover`)와 큰 숫자(`sw-num`·`ds-kpi strong` 같은 25pt 넘는 글자)는 언어가 정한 크기 그대로다.

## 언어와 컨셉

- 언어는 컨셉을 담는 그릇이다. 컨셉 카드(`references/planning.md`)의 모티프·색 역할을 언어의 정해진 자리에 옮긴다: 모티프 → 표지·간지·닫기 쪽의 장식 자리, 포인트 색 → 컨셉의 답.
- 언어마다 **시그니처 처리 1~2개**(정해진 선·면·강조 방식)를 고르고 덱 전체에서 같게 쓴다. 장식은 열린 면(표지·간지·정점·닫기)에만, 표·단계·수치 쪽은 장식 없이.

## 하지 않는 것

- 언어 둘을 한 덱에 섞기, 쪽마다 언어 바꾸기.
- 덱 전체를 언어 전용 부품 하나로 채우기(모든 쪽이 같은 배치가 된다).
- 언어 CSS 밖의 새 색·그라디언트·그림자 덧붙이기(시네마틱 다크의 무대 명암, 공공 정책형 표지의 사선 면처럼 언어에 정해진 것만).
- 시안 세 안을 같은 언어로 만들고 색만 바꾸기.
