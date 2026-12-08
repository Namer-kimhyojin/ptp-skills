# 장면 부품 (scenes.css)

설명·교육·시연형 발표에서 자주 필요한 장면을 부품으로 모았다. 디자인 언어와 무관하게 쓰고(색은 `--accent`·`--blue`를 따름), 시네마틱 다크(`lg-cine`)에서는 어두운 바탕용 색으로 바뀐다. `assets/extras/scenes.css`를 `/*DECK_CSS*/` 뒤(언어 CSS 다음)에 덧붙인다.

- 한 쪽에 부품 하나(+ 짧은 설명 하나)가 기본이다. 두 부품을 나란히 두려면 `cn-two`처럼 2단 틀 안에 넣는다.
- 화면 모형(`sc-app`·`sc-term`·`sc-chat`·`sc-board`)은 실제 화면을 **단순하게 그린 예시**다. 실제 메뉴 이름·순서는 자료로 확인한 것만 쓰고, 쪽이나 스크립트에 "화면은 예시"를 한 번 밝힌다.
- 움직임은 `data-mo`(motion.md). 아래 예시의 `data-mo`는 권장 연출이다.
- 부품 안 클래스 이름은 덱 CSS와 겹치지 않게 정했다(`.menu`·`.top`·`.flag`·`.later`). 덱의 `.side`·`.bar`·`.ask`·`.next`를 부품 안에 쓰지 않는다.

| 부품 | 장면 | 어울리는 beat |
|---|---|---|
| `sc-vs` | 같은 요청의 두 결과(✕/✓) | frame |
| `sc-route` | 오르는 계단 길(여정 지도) | frame |
| `sc-num` | 번호 단계(큰 번호 + 설명) | build |
| `sc-app` | 앱 화면 모형(메뉴·탭·입력칸·목록) | build |
| `sc-term` | 터미널 명령 | build |
| `sc-chat` | AI 대화 | proof |
| `sc-anno` | 코드·문서 해부(구역 번호 + 설명) | build |
| `sc-loop` | 순환 고리(네 점 + 가운데) | build |
| `sc-ver` | 버전 기록 띠 | proof |
| `sc-board` | 요청 게시판(상태 표시) | proof |
| `sc-ways` | 갈래 셋(조건 함께) | build |
| `sc-evo` | 지금 → 다음 → 그다음 | peak · close |
| `sc-todo` | 오늘 할 일(시간 + 일) | act |

## sc-vs — 두 결과 비교

```html
<div class="sc-vs"><div class="no strike" data-mo="rise"><span class="mark"><i>✕</i>스킬 없이</span><q>보도자료 써줘</q><ul><li>일반 기사체</li><li>인용문 빠짐</li></ul></div>
<div class="yes" data-mo="rise" style="--mo-d:500ms"><span class="mark"><i>✓</i>스킬과 함께</span><q>보도자료 써줘</q><ul><li>재단 배포 양식 HWPX</li><li>제목 3안</li></ul></div></div>
```

- `.strike`를 붙이면 ✕ 쪽 목록에 취소선. 두 쪽 항목 수를 맞춘다.

## sc-route — 계단 길

```html
<div class="sc-route" data-motif style="--n:4;--rise:15mm"><div class="st" data-mo="rise"><small>01</small><b>설치</b><span>내 AI에 넣기</span></div>…<div class="st goal" data-mo="rise"><small>04</small><b>나누기</b><span>동료와 함께</span></div></div>
```

- `--n` 칸 수, `--rise` 한 칸 높이. `.goal` 마지막 칸 강조, `.dim` 흐린 칸. 여정형 컨셉의 모티프로 좋다(`data-motif`).

## sc-num — 번호 단계

```html
<ol class="sc-num"><li data-mo="rise">왼쪽 메뉴 <b>Customize</b> › <b>Plugins</b></li><li data-mo="rise"><b>Add marketplace</b><small>주소 <code>…</code> · 처음 한 번만</small></li><li class="key" data-mo="rise">묶음 고르고 <b>Add</b></li></ol>
```

- 번호는 자동(01, 02 …). `li.key` 강조, `small` 보충 한 줄.

## sc-app — 앱 화면 모형

```html
<div class="sc-app" data-mo="rise"><div class="menu"><span>새 대화</span><span class="on">Customize</span></div>
<div class="body"><div class="tabs"><span>Skills</span><span class="on">Plugins</span></div>
<div class="field" data-mo="glow" style="--mo-d:2200ms"><span data-mo="type" style="--mo-d:700ms">저장소 주소</span><span class="btn">Add</span></div>
<div class="list"><div><b>ptp-pr</b>보도·홍보 묶음</div><div class="pick"><b>ptp-admin</b>회의·행정 묶음</div></div></div></div>
```

- 입력은 `type`(타자), 입력이 끝난 뒤 칸에 `glow`. `.pick` 고른 줄.

## sc-term — 터미널

```html
<pre class="sc-term" data-mo="rise"><span class="top"><i></i><i></i><i></i><span>Claude Code</span></span><span class="in"><span class="c"># 1. 목록 등록</span><span class="ln"><span class="p">&gt;</span><span data-mo="type" style="--mo-d:500ms;--mo-steps:44">/plugin marketplace add …</span></span><span class="ok" data-mo="rise" style="--mo-d:3000ms">✓ 설치 끝</span></span></pre>
```

- `--mo-steps`는 명령 글자 수와 비슷하게. 다음 줄의 `--mo-d`는 앞줄 타자가 끝난 뒤로.

## sc-chat — AI 대화

```html
<div class="sc-chat"><div class="me" data-mo="rise">기안문이랑 영수증으로 회의록 만들어줘</div>
<div class="ai" data-mo="rise" style="--mo-d:700ms"><span class="tag">회의 결과문서 작성 스킬 사용 중</span><br>일시·장소·참석자를 확인했습니다.</div>
<div class="ai flag" data-mo="rise" style="--mo-d:1400ms">참석자 수가 다릅니다. <b>어느 쪽이 맞나요?</b></div><div class="input">메시지 입력…</div></div>
```

- `.ai.flag` 사람에게 묻는 순간(강조 테두리). 말풍선은 세 개 안팎.

## sc-anno — 문서 해부

```html
<div class="sc-anno"><pre class="sc-code" data-mo="rise"><span class="zone z1" data-n="1"><span class="m">---</span>
<span class="k">name</span>: ptp-meeting
<span class="k">description</span>: <span class="s">…</span></span><span class="zone z2" data-n="2"><span class="h"># 작업 순서</span>
1. …</span></pre>
<div class="sc-callouts"><div data-n="1" data-mo="rise"><div><strong>이름과 설명</strong><p>AI가 고를 때 보는 곳</p></div></div>…</div></div>
```

- 구역(`.zone.z1~z3`, `data-n`)과 설명(`div[data-n]`)의 번호를 맞춘다. 글자 색: `.k` 키, `.h` 제목, `.m` 구분선, `.s` 문자열.

## sc-loop — 순환 고리

```html
<div class="sc-loop" style="--d:104mm" data-mo="focus"><i class="ring"></i><i class="orb" data-mo="orbit"></i>
<div class="pt n"><b>써 보기</b><span>실제 업무에</span></div><div class="pt e">…</div><div class="pt s">…</div><div class="pt w">…</div>
<div class="mid"><small>SKILL.md</small><strong>쓸수록 똑똑해지는 매뉴얼</strong></div></div>
```

- 점 네 개(`n`·`e`·`s`·`w`)는 시계 방향 순서. `--d` 고리 지름, 상자 너비는 지름의 1.45배.

## sc-ver — 버전 기록

```html
<div class="sc-ver" style="--n:3"><div data-mo="rise"><b>1.0.0</b><strong>처음 공개</strong><p>…</p></div>…<div class="now" data-mo="rise"><b>1.2.0</b><strong>지금 버전</strong><p>…</p></div></div>
```

- 버전·날짜는 실제 기록(git·catalog)으로 확인한 것만.

## sc-board — 요청 게시판

```html
<div class="sc-board"><div data-mo="rise"><span class="cat">사업비 관리</span><span class="txt">파일 이름을 날짜순으로</span><span class="st done">반영 완료</span></div><div><span class="cat">…</span><span class="txt">…</span><span class="st doing">처리 중</span></div><div>…<span class="st new">접수</span></div></div>
```

- 상태: `.done` 실선, `.doing` 강조, `.new` 점선. 개인정보·실제 요청자 이름은 넣지 않는다.

## sc-ways · sc-evo · sc-todo — 갈래 · 진화 · 할 일

```html
<div class="sc-ways"><div data-mo="rise"><small>팀 안에서</small><strong>zip 전달</strong><p>…</p><span class="cond">자동 업데이트 안 됨</span></div><div class="key">…</div><div>…</div></div>
<div class="sc-evo" data-motif><div><small>지금까지</small><strong>매번 설명</strong><p>…</p></div><span class="ar">→</span><div class="key"><small>오늘부터</small><strong>스킬</strong><p>…</p></div><span class="ar">→</span><div class="later"><small>다음 걸음</small><strong>에이전트</strong><p>…</p></div></div>
<div class="sc-todo"><div><span class="time">5분</span><strong>내 묶음 설치</strong><p>…</p></div><div class="key"><span class="time">20분</span><strong>내 업무를 스킬로</strong><p>…</p><q>방금 한 걸 스킬로 만들어줘</q></div><div>…</div></div>
```

- 셋 다 `.key`가 가운데 강조(포인트 색). `sc-evo`의 `.later`는 점선(아직 오지 않은 단계).

## 시네마틱 다크 쪽 문법 (languages.css)

시네마틱 다크는 표지·간지·정점·본문·닫기 쪽 문법을 모두 갖췄다.

```html
<!-- 간지(turn): 큰 번호 + 진행 띠(모티프) -->
<section class="sheet lg-cine cn-div" data-beat="turn" data-transition="flood"><div class="cn-head"><span class="k">02 · 사용</span><span>…</span></div>
<main class="v-center"><div class="body"><b class="num" data-flood-to>02</b><div><h2>사용</h2><p class="lead">이름을 몰라도, 평소처럼 맡기면 된다</p></div></div>
<ol class="cn-prog" data-motif style="--n:4"><li class="done">설치</li><li class="on">사용</li><li>만들기·고치기</li><li>나누기</li></ol></main><footer>…</footer></section>

<!-- 정점(peak): 문장 하나 -->
<section class="sheet lg-cine cn-say" data-beat="peak"><div class="cn-head">…</div><main class="v-center"><blockquote data-mo="focus"><span class="dim">남이 만든 스킬을 쓰는 것보다,</span><br><em>내 업무에 맞는 스킬</em>을 만드는 게 중요</blockquote><p>…</p></main><footer>…</footer></section>
```

- `cn-prog`의 `li.done` 지난 정거장, `li.on` 지금 정거장. 간지마다 한 칸씩 나아간다.
- `cn-say`의 `.dim`은 반대편 개념(흐림), `em`은 컨셉의 답(포인트 색).
