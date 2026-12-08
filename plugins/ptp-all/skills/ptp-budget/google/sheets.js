// ptp-budget 시트 메뉴: 빈 스프레드시트에 만들 시트 계획 (구글 호출 없음). Apps Script 전역 함수 파일.
// PROJECT(init_workbook.py google 이 스크립트에 넣는 사업 정보) → 시트마다 {name, rows, 서식…}.
// 칸 값: 글·숫자 그대로, 수식은 {f: '=…'} (머리글 칸 수식은 {f, label}).
// 수식은 열 전체 범위(집행내역!$E:$E)로 쓴다 — 표 참조가 없어 집행내역 행이 얼마나 늘어도 잡힌다.
// 집행현황 줄 구성은 scripts/init_workbook.py _status_rows 와 같다.

var STATUS_FIRST = 8; // 집행현황 첫 세세목 줄

function colLetter(n) {
  var s = '';
  while (n > 0) { var m = (n - 1) % 26; s = String.fromCharCode(65 + m) + s; n = Math.floor((n - 1) / 26); }
  return s;
}

/** 집행내역 열: 재원이 2가지 이상이면 재원구분 */
function ledgerHead(P) {
  return ['연번', '비목', '세목', '세세목', '금액', '내용', '거래일', '전표제출', '결재일', '지급방법', '지급처']
    .concat(P.재원.length >= 2 ? ['재원구분'] : []).concat(['비고', '입력자', '입력시각']);
}

function newSpec_(name) {
  return { name: name, rows: [], formats: [], merges: [], bold: [], freeze: 0, hidden: false,
    validations: [], warn: [], red: [], banding: null };
}

function put_(rows, r, c, v) {
  while (rows.length < r) rows.push([]);
  var line = rows[r - 1];
  while (line.length < c - 1) line.push('');
  line[c - 1] = v;
}

function f_(s) { return { f: s }; }

/** 집행현황: 줄 = 세세목, 비목마다 소계, 맨 끝 합계. {spec, lineRow{세세목:행}, subRow{비목:행}, total} */
function statusPlan_(P, L) {
  var s = newSpec_('집행현황');
  var R = s.rows;
  put_(R, 1, 1, P.제목);
  put_(R, 3, 1, P.기간문구);
  put_(R, 4, 1, P.사업비문구);
  put_(R, 5, 12, '(단위:원)');
  ['비목', '세목', '세세목', '재단계정', '예산', '', '집행현황', '', '', '예상집행', '', '', '예산변경(안)', '', '']
    .forEach(function (v, j) { put_(R, 6, j + 1, v); });
  ['', '', '', '', '예산액', '비율(%)', '집행액', '집행잔액', '집행율(%)', '집행예정', '예상잔액', '예상집행(%)', '예산액', '잔액', '집행율']
    .forEach(function (v, j) { put_(R, 7, j + 1, v); });
  s.merges = ['A6:A7', 'B6:B7', 'C6:C7', 'D6:D7', 'E6:F6', 'G6:I6', 'J6:L6', 'M6:O6'];
  s.bold = ['A1', 'A6:O7'];
  s.freeze = 7;

  var groups = [];
  P.lines.forEach(function (x) {
    if (groups.length && groups[groups.length - 1][0].비목 === x.비목) groups[groups.length - 1].push(x);
    else groups.push([x]);
  });
  var total = STATUS_FIRST + groups.reduce(function (n, g) { return n + g.length + 1; }, 0);
  var amt = L['금액'], cat = L['세세목'], sub = L['전표제출'];
  var lineRow = {}, subRow = {}, subs = [];
  var r = STATUS_FIRST;
  groups.forEach(function (g) {
    var a = r, runStart = r;
    g.forEach(function (x, i) {
      var newSub = i === 0 || g[i - 1].세목 !== x.세목;
      if (newSub && i) {
        if (r - 1 > runStart) s.merges.push('B' + runStart + ':B' + (r - 1));
        runStart = r;
      }
      var E = 'E' + r, M = 'M' + r;
      [i === 0 ? x.비목 : '', newSub ? x.세목 : '', x.세세목, x.재단계정 || '', x.예산,
        f_('=' + E + '/$E$' + total),
        f_('=SUMIFS(집행내역!$' + amt + ':$' + amt + ',집행내역!$' + cat + ':$' + cat + ',$C' + r +
          ',집행내역!$' + sub + ':$' + sub + ',"<>")'),
        f_('=' + E + '-G' + r), f_('=IFERROR(G' + r + '/' + E + ',0)'), '', f_('=H' + r + '-J' + r),
        f_('=IFERROR((G' + r + '+J' + r + ')/' + E + ',0)'), '',
        f_('=IF(' + M + '="",' + E + ',' + M + ')-G' + r + '-J' + r),
        f_('=IFERROR(G' + r + '/IF(' + M + '="",' + E + ',' + M + '),0)')]
        .forEach(function (v, j) { put_(R, r, j + 1, v); });
      lineRow[x.세세목] = r;
      r++;
    });
    if (r - 1 > runStart) s.merges.push('B' + runStart + ':B' + (r - 1));
    var b = r - 1, t = r;
    var sm = function (c) { return f_('=SUM(' + c + a + ':' + c + b + ')'); };
    ['', g[0].비목 + ' 소계', '', '', sm('E'), f_('=E' + t + '/$E$' + total), sm('G'), f_('=E' + t + '-G' + t),
      f_('=IFERROR(G' + t + '/E' + t + ',0)'), sm('J'), f_('=H' + t + '-J' + t), f_('=IFERROR((G' + t + '+J' + t + ')/E' + t + ',0)'),
      f_('=SUMPRODUCT((M' + a + ':M' + b + '="")*E' + a + ':E' + b + ')+SUM(M' + a + ':M' + b + ')'), sm('N'),
      f_('=IFERROR(G' + t + '/M' + t + ',0)')]
      .forEach(function (v, j) { put_(R, t, j + 1, v); });
    s.merges.push('A' + a + ':A' + t, 'B' + t + ':D' + t);
    s.bold.push('A' + t + ':O' + t);
    subRow[g[0].비목] = t;
    subs.push(t);
    r = t + 1;
  });
  var T = total;
  var add = function (c) { return f_('=' + subs.map(function (x) { return c + x; }).join('+')); };
  ['합 계', '', '', '', add('E'), f_('=E' + T + '/$E$' + T), add('G'), f_('=E' + T + '-G' + T), f_('=IFERROR(G' + T + '/E' + T + ',0)'),
    add('J'), f_('=H' + T + '-J' + T), f_('=IFERROR((G' + T + '+J' + T + ')/E' + T + ',0)'), add('M'), add('N'),
    f_('=IFERROR(G' + T + '/M' + T + ',0)')]
    .forEach(function (v, j) { put_(R, T, j + 1, v); });
  put_(R, T + 1, 13, f_('=E' + T + '-M' + T)); // 변경안 합계와 원래 예산의 차이(0 이어야 함)
  s.merges.push('A' + T + ':C' + T);
  s.bold.push('A' + T + ':O' + T);
  ['E', 'G', 'H', 'J', 'K', 'M', 'N'].forEach(function (c) { s.formats.push([c + STATUS_FIRST + ':' + c + (T + 1), '#,##0']); });
  ['F', 'I', 'L', 'O'].forEach(function (c) { s.formats.push([c + STATUS_FIRST + ':' + c + T, '0.0%']); });
  s.red = [{ range: 'H' + STATUS_FIRST + ':H' + T, formula: '=$H' + STATUS_FIRST + '<0' },
    { range: 'N' + STATUS_FIRST + ':N' + T, formula: '=$N' + STATUS_FIRST + '<0' }];
  return { spec: s, lineRow: lineRow, subRow: subRow, total: T };
}

function ledgerPlan_(P, head, L) {
  var s = newSpec_('집행내역');
  var c = L['세세목'];
  function arr(name, k) {
    return { label: name, f: '={"' + name + '";ARRAYFORMULA(IF(' + c + '2:' + c + '="","",IFERROR(VLOOKUP(' + c + '2:' + c +
      ",{'_구성'!C2:C,'_구성'!A2:B}," + k + ',FALSE),"미분류")))}' };
  }
  s.rows = [head.map(function (h) { return h === '비목' ? arr('비목', 2) : h === '세목' ? arr('세목', 3) : h; })];
  s.freeze = 1;
  s.bold = ['A1:' + colLetter(head.length) + '1'];
  s.banding = 'A1:' + colLetter(head.length);
  s.warn = [L['비목'] + '2:' + L['세목']]; // 머리글 배열 수식이 채우는 열: 손으로 쓰면 수식이 깨진다
  var col = function (k) { return L[k] + '2:' + L[k]; };
  s.validations.push({ range: col('세세목'), ref: "'_구성'!$C$2:$C$" + (1 + P.lines.length) });
  s.validations.push({ range: col('금액'), positive: true });
  ['거래일', '전표제출', '결재일'].forEach(function (k) { s.validations.push({ range: col(k), date: true }); });
  s.validations.push({ range: col('지급방법'), list: P.지급방법.slice(), allowInvalid: true });
  if (L['재원구분']) s.validations.push({ range: col('재원구분'), list: P.재원.slice() });
  s.formats.push([col('금액'), '#,##0']);
  ['거래일', '전표제출', '결재일'].forEach(function (k) { s.formats.push([col(k), 'yyyy-mm-dd']); });
  return s;
}

function configPlan_(P, st) {
  var s = newSpec_('_구성');
  s.hidden = true;
  s.rows = [['비목', '세목', '세세목', '예산', '변경예산', '', '지급방법', '재원']];
  var n = Math.max(P.lines.length, P.지급방법.length, P.재원.length);
  for (var i = 0; i < n; i++) {
    var x = P.lines[i], r = x ? st.lineRow[x.세세목] : null;
    s.rows.push([x ? x.비목 : '', x ? x.세목 : '', x ? x.세세목 : '',
      r ? f_('=집행현황!E' + r) : '', r ? f_('=IF(집행현황!M' + r + '="","",집행현황!M' + r + ')') : '', '',
      i < P.지급방법.length ? P.지급방법[i] : '', i < P.재원.length ? P.재원[i] : '']);
  }
  return s;
}

function summaryPlan_(P, st, L) {
  var s = newSpec_('요약');
  var T = st.total, p0 = P.기간[0].split('-').map(Number), p1 = P.기간[1].split('-').map(Number);
  var d0 = 'DATE(' + p0.join(',') + ')', d1 = 'DATE(' + p1.join(',') + ')';
  s.rows = [[P.사업명], ['기준일', f_('=TEXT(TODAY(),"yyyy-mm-dd")')], [],
    ['구분', '예산', '집행', '잔액', '집행률', '기간 경과율'],
    // 예산 = 예산변경(안) M열(안 바꾼 줄은 원래 예산)
    ['전체', f_('=집행현황!M' + T), f_('=집행현황!G' + T), f_('=B5-C5'), f_('=IFERROR(C5/B5,0)'),
      f_('=MAX(0,MIN(1,(TODAY()-' + d0 + '+1)/(' + d1 + '-' + d0 + '+1)))')],
    [], ['비목', '예산', '집행', '잔액', '집행률', '막대']];
  Object.keys(st.subRow).forEach(function (b) {
    var r = s.rows.length + 1, sr = st.subRow[b];
    s.rows.push([b, f_('=집행현황!M' + sr), f_('=집행현황!G' + sr), f_('=B' + r + '-C' + r), f_('=IFERROR(C' + r + '/B' + r + ',0)'),
      f_('=SPARKLINE(E' + r + ',{"charttype","bar";"max",1})')]);
  });
  var rows = P.lines.map(function (x) { return st.lineRow[x.세세목]; });
  var budget = function (r) { return 'IF(집행현황!M' + r + '="",집행현황!E' + r + ',집행현황!M' + r + ')'; };
  var over = rows.map(function (r) { return '(집행현황!G' + r + '>' + budget(r) + ')'; }).join('+');
  var short = rows.map(function (r) { return '((' + budget(r) + ')-집행현황!G' + r + '-N(집행현황!J' + r + ')<0)'; }).join('+');
  var D = L['세세목'], H = L['전표제출'];
  s.rows.push([], ['경고', '건수'], ['예산 초과 세세목', f_('=' + over)], ['부족 예상 세세목(집행예정 포함)', f_('=' + short)],
    ['전표 미제출 건', f_('=COUNTIFS(집행내역!' + D + ':' + D + ',"<>",집행내역!' + H + ':' + H + ',"")')]);
  s.formats = [['B5:D', '#,##0'], ['E5:F', '0.0%']];
  s.bold = ['A1', 'A4:F4', 'A7:F7'];
  return s;
}

function basisPlan_(P) {
  var s = newSpec_('예산근거');
  var keys = P.줄재원 ? P.재원.slice() : [];
  s.rows = [['출처', P.출처 || ''], [], ['순번', '비목', '세목', '세세목', '예산'].concat(keys, ['재단계정', '근거'])];
  var total = 0, sums = keys.map(function () { return 0; });
  P.lines.forEach(function (x, i) {
    var lf = x.재원 || {};
    total += x.예산;
    keys.forEach(function (k, j) { sums[j] += lf[k] || 0; });
    s.rows.push([i + 1, x.비목, x.세목, x.세세목, x.예산].concat(keys.map(function (k) { return lf[k] || 0; }), [x.재단계정 || '', x.근거 || '']));
  });
  s.rows.push(['합계', '', '', '', total].concat(sums));
  s.formats = [['E4:' + colLetter(5 + keys.length), '#,##0']];
  s.bold = ['A3:' + colLetter(7 + keys.length) + '3'];
  s.freeze = 3;
  return s;
}

/** 만들 시트 계획(시트 순서 = 배열 순서) */
function sheetPlan(P) {
  var head = ledgerHead(P);
  var L = {};
  head.forEach(function (h, i) { L[h] = colLetter(i + 1); });
  var st = statusPlan_(P, L);
  return [summaryPlan_(P, st, L), st.spec, ledgerPlan_(P, head, L), basisPlan_(P), configPlan_(P, st)];
}
