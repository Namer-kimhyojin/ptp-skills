// https://gw.ptp.or.kr 에서 전자결재 > 문서함 > 부서 문서 > 부서 내부문서 화면을 연 뒤 실행한다.
// 조회 전용. 마지막 줄의 날짜만 바꾼다. 화면의 기간·쪽 번호와 관계없이 전체를 읽는다.
window.__trip = (() => {
  const S = { rows: {}, docs: [], failed: [], excluded: 0, done: false, error: '' };
  const shift = (d, n) => { const x = new Date(d + 'T00:00:00Z'); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  const ymd = d => d.replace(/-/g, '');
  const clean = s => String(s || '').replace(/[\s\u00a0\ufeff]+/g, ' ').replace(/\|/g, '/').trim();
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  async function list(from, to) {
    let out = [], page = 1, total = 1;
    while (out.length < total && page < 50) {
      const body = new URLSearchParams({ page, pageSize: 100, skip: (page - 1) * 100, take: 100, c_dititle: '', fromDate: ymd(from), toDate: ymd(to) });
      const r = await fetch('/ea/neos/edoc/document/record/board/common/getRecordInnerDocList.do', { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8', 'X-Requested-With': 'XMLHttpRequest' }, body });
      let j; try { j = JSON.parse(await r.text()); } catch (e) { throw new Error('목록 조회 실패: 로그인 상태 확인 필요'); }
      if (!j.list) throw new Error('목록 형식이 바뀜');
      total = Number(j.totalCount) || 0;
      if (!j.list.length) break;
      out = out.concat(j.list); page++;
    }
    const m = new Map(out.map(d => [d.C_DIKEYCODE, d]));
    if (m.size < total) throw new Error('목록 일부만 조회됨: ' + m.size + '/' + total);
    return [...m.values()];
  }
  function parse(text) {
    const f = (a, b) => { const m = text.match(new RegExp(a + '\\s*(.*?)\\s*' + b)); return m ? clean(m[1]) : ''; };
    return { dept: f('소\\s*속', '직\\s*위'), name: f('성\\s*명', '구\\s*분'), when: f('일\\s*시', '비\\s*고'), note: f('비\\s*고', '외근장소'), place: f('외근장소', '예\\s*산\\s*명'), budget: f('예\\s*산\\s*명', '위와 같이'), by: clean((text.match(/신\s*청\s*인\s*:?\s*(\S+)/) || [])[1]) };
  }
  async function load(d) {
    const id = d.C_DIKEYCODE, f = document.createElement('iframe');
    f.style.cssText = 'position:absolute;left:-5000px;width:1200px;height:900px';
    // 이 메뉴의 기본 보기(multiViewYN=N)는 PC 뷰어 앱을 띄우므로 웹 보기 주소를 쓴다.
    f.src = '/ea/edoc/eapproval/docCommonDraftView.do?' + new URLSearchParams({ multiViewYN: 'Y', diSeqNum: 'undefined', miSeqNum: 'undefined', diKeyCode: id, tiFormGb: '0', diStatus: '008', socketList: 'Y' });
    document.body.appendChild(f);
    let text = ''; const t0 = Date.now();
    while (Date.now() - t0 < 25000) {
      await sleep(300);
      try { text = f.contentDocument.getElementById('tabFrame').contentDocument.body.innerText.replace(/\s+/g, ' '); } catch (e) { text = ''; }
      if (/신\s*청\s*인\s*:?\s*\S/.test(text)) break;
    }
    f.remove();
    const p = parse(text);
    if (!p.when || !p.name) { S.failed.push(d); return; }
    S.rows[id] = [d.DOCNUMFORUSER, d.C_DITITLE, p.dept, p.name, p.when, p.note, p.place, p.budget, p.by].map(clean).join('|');
  }
  async function run(q) {
    S.done = false; q = [...q];
    await Promise.all([1, 2, 3].map(async () => { while (q.length) await load(q.shift()); }));
    S.done = true;
  }
  const lines = () => S.docs.map(d => S.rows[d.C_DIKEYCODE]).filter(Boolean).filter(l => {
    const m = l.split('|')[4].match(/(\d{4})\.(\d\d)\.(\d\d)/); if (!m) return true;
    const day = m[1] + '-' + m[2] + '-' + m[3]; return day >= S.start && day <= S.end; });
  const sum = a => { let h = 7; for (const c of a.join('\n')) h = (h * 31 + c.codePointAt(0)) % 1000000007; return h; };
  return {
    async start(start, end) {
      S.start = start; S.end = end;
      const open = [...Array(window.frames.length).keys()].some(i => { try { return /RecordInnerBoardCommonList/.test(window.frames[i].location.pathname); } catch (e) { return false; } });
      if (!open) { S.error = '부서 내부문서 화면이 아님: 전자결재 > 문서함 > 부서 문서 > 부서 내부문서로 들어간 뒤 다시 실행'; S.done = true; return; }
      try {
        // 목록은 결재가 끝난 등록일 기준이라 앞뒤 30일을 더 조회한 뒤 외근일로 거른다.
        const all = (await list(shift(start, -30), shift(end, 30))).filter(d => /^\s*\[외근\]/.test(d.C_DITITLE));
        const dead = d => d.C_RIDELETEOPT === 'd';
        S.excluded = all.filter(dead).length;
        S.docs = all.filter(d => !dead(d)).sort((a, b) => a.C_DIKEYCODE - b.C_DIKEYCODE);
        await run(S.docs);
      } catch (e) { S.error = String(e.message || e); S.done = true; }
    },
    retry() { const q = S.failed; S.failed = []; run(q); return 'started'; },
    status() { const l = lines(); return { done: S.done, error: S.error, read: Object.keys(S.rows).length + '/' + S.docs.length, count: l.length, checksum: sum(l), failed: S.failed.map(d => d.DOCNUMFORUSER + ' ' + clean(d.C_DITITLE)), drafters: S.docs.reduce((o, d) => (o[d.USERNAME] = (o[d.USERNAME] || 0) + 1, o), {}), excluded_deleted: S.excluded }; },
    rows(a, b) { return lines().slice(a, b); }
  };
})();
window.__trip.start('2026-10-01', '2026-12-24'); 'started'
