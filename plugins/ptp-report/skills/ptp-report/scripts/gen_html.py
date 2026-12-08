"""내용 파일 → 편집모드가 있는 단일 HTML 보고서.

  python gen_html.py content.py 보고서.html
"""
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_common as R

AL = {'C': 'center', 'L': 'left', 'R': 'right'}


def rich(s):
    s = html.escape(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<span class="bk">\1</span>', s)
    return s.replace('\n', '<br>')


def para(cls, n, x):
    return '<div class="p %s"><span class="n">%s</span><span class="x">%s</span></div>' % (cls, html.escape(n), rich(x))


class Gen:
    def __init__(self, c):
        self.c = c
        self.tno = 0

    def ttl(self, title):
        self.tno += 1
        return '<div class="ttl">&lt;표 %d&gt; %s</div>' % (self.tno, html.escape(title))

    def table(self, b):
        ttl, ratio, align, head, rows, notes, opt = R.table_parts(b)
        out = [self.ttl(ttl)]
        if opt.get('unit'):
            out.append('<div class="unit">%s</div>' % html.escape(opt['unit']))
        cols = ''.join('<col style="width:%.2f%%">' % (100.0 * r / sum(ratio)) for r in ratio)
        th = ''.join('<th>%s</th>' % rich(h) for h in head)
        trs = []
        for i, r in enumerate(rows):
            tot = opt.get('total') and i == len(rows) - 1
            tds = ''.join('<td style="text-align:%s">%s</td>' % (AL[align[j]], rich(v)) for j, v in enumerate(r))
            trs.append('<tr%s>%s</tr>' % (' class="tot"' if tot else '', tds))
        cls = ' class="roomy"' if opt.get('roomy') else ''
        out.append('<table%s><colgroup>%s</colgroup><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (cls, cols, th, ''.join(trs)))
        if b[0] == 'ref':
            out += [para('note in-ref', '※', n) for n in notes]
            return '<div class="refbox"><div class="reftitle">【 참고 】</div>%s</div>' % ''.join(out)
        return ''.join(out)

    def flow(self, b):
        _, title, steps = b
        n = len(steps)
        arrow_w = 4.0
        box_w = (100 - arrow_w * (n - 1)) / n
        cols = ''.join('<col style="width:%.2f%%">' % (box_w if i % 2 == 0 else arrow_w) for i in range(2 * n - 1))
        rows = [[], [], []]
        for i, (name, desc, owner) in enumerate(steps):
            if i:
                rows[0].append('<td class="arr" rowspan="3">▶</td>')
            rows[0].append('<td class="fs">%s</td>' % rich(name))
            rows[1].append('<td>%s</td>' % rich(desc))
            rows[2].append('<td class="fo">%s</td>' % rich(owner))
        body = ''.join('<tr>%s</tr>' % ''.join(r) for r in rows)
        return self.ttl(title) + '<table class="flow"><colgroup>%s</colgroup><tbody>%s</tbody></table>' % (cols, body)

    def org(self, b):
        title = b[1] if len(b) > 1 else '조직 구성(안)'
        o = self.c.ORG
        teams = o['teams']
        if len(teams) != 4:
            raise SystemExit('ORG["teams"]는 4개여야 합니다(4열 격자)')
        cell = lambda cls, txt, cs=1: '<td class="%s"%s>%s</td>' % (cls, ' colspan="%d"' % cs if cs > 1 else '', txt)
        main_name, main_sub, duties = o['main']
        main = '<span class="bk">%s</span><br><span class="sub">%s</span><br>%s' % (
            rich(main_name), rich(main_sub), '<br>'.join(rich(d) for d in duties))
        lt, lx = o['left']
        rt, rx = o['right']
        rows = [
            cell('nb', '') + cell('top', rich(o['top']), 2) + cell('nb', ''),
            cell('nb arr', '▼', 4),
            cell('side', '<span class="bk">%s</span><br>%s' % (rich(lt), rich(lx))) + cell('main', main, 2) +
            cell('side dash', '<span class="bk">%s</span><br>%s' % (rich(rt), rich(rx))),
            cell('nb arr', '▼', 4),
            ''.join(cell('tm', rich(t[0])) for t in teams),
            ''.join(cell('fn', '<br>'.join('◦ ' + rich(f) for f in t[1])) for t in teams),
            ''.join(cell('lk', '<span class="bk">연계</span><br>' + '<br>'.join(rich(x) for x in t[2])) for t in teams),
            cell('nb arr', '▲▼', 4),
            cell('band', rich(o['bottom'][0]), 2) + cell('band', rich(o['bottom'][1]), 2),
        ]
        out = self.ttl(title) + '<table class="org"><colgroup>%s</colgroup><tbody>%s</tbody></table>' % (
            '<col style="width:25%">' * 4, ''.join('<tr>%s</tr>' % r for r in rows))
        if o.get('note'):
            out += para('note', '※', o['note'])
        return out

    def block(self, b):
        k = b[0]
        if k == 'p':
            return para(b[1], b[2], b[3])
        if k in ('table', 'ref'):
            return self.table(b)
        if k == 'flow':
            return self.flow(b)
        if k == 'org':
            return self.org(b)
        raise SystemExit('알 수 없는 블록: %r' % (b,))

    def build(self):
        secs = []
        for i, pg in enumerate(R.pages(self.c), 1):
            body = []
            if i == 1:
                body.append('<div class="titlebox">%s</div>' % html.escape(self.c.TITLE))
                body.append('<div class="sumbox"><div class="sumhead">【 보고 요지 】</div>%s</div>' %
                            ''.join(para('sum', n, x) for n, x in self.c.SUMMARY))
            if pg['attach']:
                lab, att = pg['attach']
                body.append('<div class="att-head"><span class="att-label">%s</span></div><div class="att-title">%s</div>' %
                            (html.escape(lab), html.escape(att)))
            body += [self.block(b) for b in pg['blocks']]
            secs.append('<section class="page">%s<div class="pno">- %d -</div></section>' % (''.join(body), i))
        return ''.join(secs)


CSS = r'''
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;700&display=swap');
:root{--sans:'Pretendard','Noto Sans CJK KR','Malgun Gothic',sans-serif;--serif:'Noto Serif KR','Noto Serif CJK KR','바탕',serif}
*{box-sizing:border-box}
body{margin:0;background:#e9e9e9;color:#000}
.page{width:210mm;height:297mm;padding:25mm 20mm 25mm;margin:8mm auto;background:#fff;position:relative;overflow:hidden;box-shadow:0 1px 6px rgba(0,0,0,.25)}
.pno{position:absolute;left:0;right:0;bottom:12mm;text-align:center;font:10pt var(--sans)}
.titlebox{border-top:3px double #000;border-bottom:3px double #000;text-align:center;font:700 21pt/1.35 var(--sans);padding:3.2mm 0}
.sumbox{border:1px solid #000;margin-top:4.5mm;padding:2.2mm 4mm 2.6mm}
.sumhead{text-align:center;font:700 11pt/1.6 var(--sans);margin-bottom:.6mm}
.p{display:flex;align-items:baseline}
.p .n{flex:none}
.p .x{flex:1;text-align:left;word-break:keep-all;overflow-wrap:anywhere}
.bk{font-weight:700}
.sum{font:11pt/1.6 var(--serif)}
.sum .n{width:6.4mm}
.h1{margin-top:3.7mm;font:700 15pt/1.5 var(--sans)}
.h1 .n{width:7mm}
.h2{margin-top:2.2mm;margin-left:2.5mm;font:700 12pt/1.55 var(--sans)}
.h2 .n{width:6.7mm}
.h3{margin-top:1mm;margin-left:7mm;font:11pt/1.6 var(--serif)}
.h3 .n{width:6.4mm}
.h4{margin-left:13.4mm;font:10.5pt/1.6 var(--serif)}
.h4 .n{width:3.9mm}
.note{margin-left:13.4mm;margin-top:.6mm;font:9.5pt/1.55 var(--sans)}
.note .n{width:3.9mm}
.note.in-ref{margin-left:0}
.ttl{text-align:center;font:700 10pt/1.4 var(--sans);margin:1.6mm 0 .4mm}
.unit{text-align:right;font:9.5pt/1.4 var(--sans);margin-bottom:.4mm}
table{width:100%;border-collapse:collapse;table-layout:fixed;font:9.5pt/1.3 var(--sans);margin:0 0 2.5mm}
th,td{border:.5pt solid #666;padding:1.15mm 2mm;word-break:keep-all}
table.roomy th,table.roomy td{padding:1.5mm 2.2mm}
th{background:#D9D9D9;font-weight:700;text-align:center}
tr.tot td{background:#EEEEEE;font-weight:700}
.refbox{border:1px dashed #000;padding:2mm 3mm 2.4mm;margin:2mm 0 2.5mm}
.refbox table{margin-bottom:1mm}
.reftitle{font:700 10.5pt/1.5 var(--sans)}
.att-head{margin-top:1mm}
.att-label{display:inline-block;border:1px solid #000;padding:.6mm 2.6mm;font:700 11pt/1.5 var(--sans)}
.att-title{text-align:center;font:700 16pt/1.4 var(--sans);margin:3mm 0 2mm}
table.flow td{text-align:center;vertical-align:middle;padding:1.15mm 1mm}
table.flow td.fs{background:#D9D9D9;font-weight:700}
table.flow td.fo{background:#EEEEEE}
td.arr{border:none;color:#666;font-size:8pt;padding:0}
table.org td{text-align:center;vertical-align:middle;padding:1.2mm 1.5mm}
table.org td.nb{border:none;padding:.3mm 0}
table.org td.main{background:#DCE6F2;border:1.5pt solid #1F4E79}
table.org td.dash{border:.5pt dashed #666}
table.org td.tm{background:#D9D9D9;font-weight:700}
table.org td.fn{text-align:left;vertical-align:top}
table.org td.lk{background:#EEEEEE;text-align:left}
table.org td.band{background:#F2F2F2}
table.org .sub{font-size:9pt}
#tb{position:fixed;top:10px;right:10px;z-index:9;display:flex;gap:6px}
#tb button{font:600 13px var(--sans);padding:6px 11px;border:1px solid #888;border-radius:4px;background:#fff;cursor:pointer}
#tb button.on{background:#1F4E79;color:#fff;border-color:#1F4E79}
body.editing [contenteditable]{outline:1px dashed #9bb7d6}
@page{size:A4;margin:0}
@media print{body{background:#fff}#tb{display:none}.page{margin:0;box-shadow:none;page-break-after:always}body.editing [contenteditable]{outline:none}}
'''

JS = r'''
(function(){
var KEY='__KEY__';
var SEL='.page .x, td, th, .titlebox, .ttl, .unit, .sumhead, .reftitle, .att-label, .att-title';
var doc=document.getElementById('doc');
try{var s=localStorage.getItem(KEY); if(s){doc.innerHTML=s;}}catch(e){}
function setEdit(on){
  document.querySelectorAll(SEL).forEach(function(el){ if(on){el.setAttribute('contenteditable','true');} else {el.removeAttribute('contenteditable');} });
  document.body.classList.toggle('editing',on);
  document.getElementById('bEdit').classList.toggle('on',on);
  document.getElementById('bEdit').textContent=on?'편집 끝내기':'편집 모드';
}
setEdit(false);
var editing=false;
document.getElementById('bEdit').onclick=function(){editing=!editing;setEdit(editing);};
doc.addEventListener('input',function(){ try{localStorage.setItem(KEY,doc.innerHTML);}catch(e){} });
document.getElementById('bSave').onclick=function(){
  var c=document.documentElement.cloneNode(true);
  c.querySelectorAll('[contenteditable]').forEach(function(el){el.removeAttribute('contenteditable');});
  var b=c.querySelector('body'); b.classList.remove('editing');
  var be=c.querySelector('#bEdit'); be.classList.remove('on'); be.textContent='편집 모드';
  var txt='<!DOCTYPE html>'+String.fromCharCode(10)+c.outerHTML;
  var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([txt],{type:'text/html;charset=utf-8'}));
  a.download=(document.title||'report')+'.html';
  document.body.appendChild(a); a.click(); a.remove();
};
document.getElementById('bReset').onclick=function(){
  if(confirm('편집한 내용을 지우고 원본으로 되돌릴까요?')){ try{localStorage.removeItem(KEY);}catch(e){} location.reload(); }
};
document.getElementById('bPrint').onclick=function(){ if(editing){editing=false;setEdit(false);} window.print(); };
})();
'''


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    c = R.load_content(sys.argv[1])
    out = Path(sys.argv[2])
    g = Gen(c)
    pages = g.build()
    js = JS.replace('__KEY__', c.KEY.replace("'", ''))
    doc = ('<!DOCTYPE html>\n<html lang="ko"><head><meta charset="utf-8"><title>%s</title><style>%s</style></head>'
           '<body><div id="tb"><button id="bEdit">편집 모드</button><button id="bSave">저장(HTML)</button>'
           '<button id="bReset">원본 복원</button><button id="bPrint">인쇄</button></div>'
           '<div id="doc">%s</div><script>%s</script></body></html>') % (html.escape(c.TITLE), CSS, pages, js)
    out.write_text(doc, encoding='utf-8')
    print('HTML 저장:', out, '| 쪽', pages.count('class="page"'), '| 표', g.tno)


if __name__ == '__main__':
    main()
