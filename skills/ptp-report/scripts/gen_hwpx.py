"""내용 파일 → HWPX 보고서 (다른 스킬 없이 동작, lxml만 필요).

  python gen_hwpx.py content.py 보고서.hwpx

바탕 파일은 ../assets/base.hwpx(한글에서 빈 A4 문서를 HWPX로 저장한 것)이다.
글꼴·글자모양·문단모양·테두리를 그 header.xml에 덧붙이고 본문(section0.xml)을 새로 쓴다.
"""
import copy
import re
import sys
import zipfile
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_common as R

BASE = Path(__file__).resolve().parent.parent / 'assets' / 'base.hwpx'

HP = 'http://www.hancom.co.kr/hwpml/2011/paragraph'
HH = 'http://www.hancom.co.kr/hwpml/2011/head'
HC = 'http://www.hancom.co.kr/hwpml/2011/core'
NS = {'hp': HP, 'hh': HH, 'hc': HC}
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'


def q(p, t):
    return '{%s}%s' % (NS[p], t)


# 용지 A4, 본문이 위아래 끝에서 각 25mm 안쪽: 위 20+머리말 5, 아래 15+꼬리말 10, 좌우 20mm
MARGIN = dict(left=5669, right=5669, top=5669, bottom=4252, header=1417, footer=2835, gutter=0)
BODY_W = 59528 - MARGIN['left'] - MARGIN['right']        # 48190
CELL = (510, 326)            # 기본 셀 여백 좌우·위아래 (HTML 1.15mm 2mm 대응)
ROOMY = (620, 420)           # 넉넉한 표
REF_LR, REF_TB = 850, 560    # 참고 상자 안쪽 여백
SANS, SERIF = 2, 3           # 덧붙이는 글꼴 id: Pretendard, Noto Serif KR


class Header:
    def __init__(self, xml):
        self.root = etree.fromstring(xml)
        h = self.root
        for pp in h.iter(q('hh', 'paraPr')):
            pp.attrib.pop('textDir', None)
        for ff in h.iter(q('hh', 'fontface')):
            fonts = ff.findall('hh:font', NS)
            for fid, face in ((SANS, 'Pretendard'), (SERIF, 'Noto Serif KR')):
                f = copy.deepcopy(fonts[0])
                f.set('id', str(fid)); f.set('face', face); f.set('type', 'TTF'); f.set('isEmbedded', '0')
                ff.append(f)
            ff.set('fontCnt', str(len(ff.findall('hh:font', NS))))
        g = lambda t: h.find('.//hh:%s' % t, NS)
        self.charG, self.paraG, self.bfG = g('charProperties'), g('paraProperties'), g('borderFills')
        self.cp0 = h.find('.//hh:charPr[@id="0"]', NS)
        self.pp0 = h.find('.//hh:paraPr[@id="0"]', NS)
        self.bf_tpl = self.bfG[-1]

    @staticmethod
    def next_id(g):
        return max(int(e.get('id')) for e in g) + 1

    def charpr(self, height, font, bold=False, color='#000000'):
        c = copy.deepcopy(self.cp0)
        cid = self.next_id(self.charG)
        c.set('id', str(cid)); c.set('height', str(height)); c.set('textColor', color)
        fr = c.find('hh:fontRef', NS)
        for k in fr.attrib:
            fr.set(k, str(font))
        for e in c.findall('hh:bold', NS):
            c.remove(e)
        if bold:   # 순서: fontRef ratio spacing relSz offset (italic) bold underline ...
            anchor = c.find('hh:italic', NS)
            if anchor is None:
                anchor = c.find('hh:offset', NS)
            anchor.addnext(etree.Element(q('hh', 'bold')))
        self.charG.append(c)
        return cid

    def parapr(self, align='LEFT', left=0, intent=0, prev=0, nxt=0, line=160):
        p = copy.deepcopy(self.pp0)
        pid = self.next_id(self.paraG)
        p.set('id', str(pid))
        p.find('hh:align', NS).set('horizontal', align)
        p.find('hh:breakSetting', NS).set('breakNonLatinWord', 'KEEP_WORD')
        vals = (('intent', intent), ('left', left), ('prev', prev), ('next', nxt))
        sw_case, sw_def = p.find('.//hp:case', NS), p.find('.//hp:default', NS)
        if sw_case is not None:            # 한글 2022 이후 저장본: switch(case=값, default=2배)
            blocks = ((sw_case, 1), (sw_def, 2))
        else:                              # 한글 2020 저장본: margin 직접
            blocks = ((p, 1),)
        for blk, mul in blocks:
            m = blk.find('hh:margin', NS)
            for k, v in vals:
                e = m.find('hc:' + k, NS)
                e.set('value', str(v * mul)); e.set('unit', 'HWPUNIT')
            blk.find('hh:lineSpacing', NS).set('value', str(line))
        self.paraG.append(p)
        return pid

    def borderfill(self, sides, face=None):
        b = copy.deepcopy(self.bf_tpl)
        bid = self.next_id(self.bfG)
        b.set('id', str(bid))
        for side in ('left', 'right', 'top', 'bottom'):
            t, w, col = sides.get(side, ('NONE', '0.1 mm', '#000000'))
            e = b.find('hh:%sBorder' % side, NS)
            e.set('type', t); e.set('width', w); e.set('color', col)
        d = b.find('hh:diagonal', NS)
        if d is not None:
            d.set('type', 'NONE')
        for fb in b.findall('hc:fillBrush', NS):
            b.remove(fb)
        if face:
            fb = etree.SubElement(b, q('hc', 'fillBrush'))
            etree.SubElement(fb, q('hc', 'winBrush'), faceColor=face, hatchColor='#999999', alpha='0')
        self.bfG.append(b)
        return bid

    def finish(self):
        for g in (self.charG, self.paraG, self.bfG):
            g.set('itemCnt', str(len(g)))
        return etree.tostring(self.root, xml_declaration=True, encoding='UTF-8', standalone=True)


def est_lines(text, width, size):
    """글자 폭으로 줄 수 추정(한글 1em, 영문·숫자 0.55em)."""
    n = 0
    for line in R.plain(text).split('\n'):
        w = sum(size * (1.0 if ord(ch) > 0x2E80 else 0.55) for ch in line)
        n += max(1, -(-int(w) // max(1, width)))
    return n


class Gen:
    def __init__(self, c, header_xml, section_xml):
        self.c = c
        H = self.H = Header(header_xml)
        self.CH = {
            'title': H.charpr(2100, SANS, True), 'h1': H.charpr(1500, SANS, True), 'h2': H.charpr(1200, SANS, True),
            'body': H.charpr(1100, SERIF), 'bodyB': H.charpr(1100, SERIF, True),
            'h4': H.charpr(1050, SERIF), 'h4B': H.charpr(1050, SERIF, True),
            'sumhead': H.charpr(1100, SANS, True), 'tbl': H.charpr(950, SANS), 'tblB': H.charpr(950, SANS, True),
            'note': H.charpr(950, SANS), 'noteB': H.charpr(950, SANS, True), 'ttl': H.charpr(1000, SANS, True),
            'pno': H.charpr(1000, SANS), 'arrow': H.charpr(800, SANS, False, '#808080'),
            'att': H.charpr(1100, SANS, True), 'attT': H.charpr(1600, SANS, True), 'ref': H.charpr(1050, SANS, True),
        }
        P_ = H.parapr
        self.PA = {
            'first': P_('CENTER', 0, 0, 0, 0, 100), 'box': P_('LEFT', 0, 0, 1250, 0, 100),
            'h1': P_('LEFT', 0, -2000, 1050, 0, 150), 'h2': P_('LEFT', 700, -1900, 620, 0, 155),
            'h3': P_('LEFT', 2000, -1800, 280, 0, 160), 'h4': P_('LEFT', 3800, -1100, 0, 0, 160),
            'note': P_('LEFT', 3800, -1100, 170, 0, 155), 'noteR': P_('LEFT', 0, -1100, 200, 0, 150),
            'sumhead': P_('CENTER', 0, 0, 0, 170, 160), 'sum': P_('LEFT', 0, -1800, 0, 0, 160),
            'ttl': P_('CENTER', 0, 0, 450, 110, 140), 'ttlR': P_('CENTER', 0, 0, 200, 110, 140),
            'unit': P_('RIGHT', 0, 0, 0, 0, 140),
            'tblp': P_('LEFT', 0, 0, 80, 700, 100), 'tblpu': P_('LEFT', 0, 0, 0, 700, 100), 'tblin': P_('LEFT', 0, 0, 0, 0, 100),
            'refp': P_('LEFT', 0, 0, 450, 700, 100), 'refhead': P_('LEFT', 0, 0, 0, 60, 150),
            'cC': P_('CENTER', 0, 0, 0, 0, 130), 'cL': P_('LEFT', 0, 0, 0, 0, 130), 'cR': P_('RIGHT', 0, 0, 0, 0, 130),
            'titlecell': P_('CENTER', 0, 0, 0, 0, 135),
            'attlab': P_('LEFT', 0, 0, 0, 0, 100), 'atttitle': P_('CENTER', 0, 0, 850, 570, 140),
        }
        cell = ('SOLID', '0.12 mm', '#666666'); blk = ('SOLID', '0.12 mm', '#000000')
        dbl = ('DOUBLE_SLIM', '0.7 mm', '#000000'); dash = ('DASH', '0.12 mm', '#000000'); dashg = ('DASH', '0.12 mm', '#666666')
        strong = ('SOLID', '0.5 mm', '#1F4E79')
        ALL = lambda s: {k: s for k in ('left', 'right', 'top', 'bottom')}
        bf = H.borderfill
        self.BF = {
            'none': bf({}), 'cell': bf(ALL(cell)), 'head': bf(ALL(cell), '#D9D9D9'), 'tot': bf(ALL(cell), '#EEEEEE'),
            'box': bf(ALL(blk)), 'title': bf({'top': dbl, 'bottom': dbl}), 'ref': bf(ALL(dash)),
            'collab': bf(ALL(dashg)), 'main': bf(ALL(strong), '#DCE6F2'), 'band': bf(ALL(cell), '#F2F2F2'),
        }
        self.sec = etree.fromstring(section_xml)
        self.pid = 1000000000
        self.tid = 2000000000
        self.tno = 0

    # ---------------------------------------------------------------- 기본 조각
    def nid(self):
        self.pid += 1
        return str(self.pid)

    def runs(self, text, base, bold):
        out = []
        for part, b in R.split_bold(text):
            r = etree.Element(q('hp', 'run'), charPrIDRef=str(bold if b else base))
            t = etree.SubElement(r, q('hp', 't'))
            t.text = part
            if part[0].isspace() or part[-1].isspace():
                t.set(XML_SPACE, 'preserve')
            out.append(r)
        return out

    def P(self, pp, runs=(), page_break=False):
        p = etree.Element(q('hp', 'p'), id=self.nid(), paraPrIDRef=str(pp), styleIDRef='0',
                          pageBreak='1' if page_break else '0', columnBreak='0', merged='0')
        runs = list(runs)
        if not runs:
            r = etree.Element(q('hp', 'run'), charPrIDRef=str(self.CH['body']))
            etree.SubElement(r, q('hp', 't'))
            runs = [r]
        for r in runs:
            p.append(r)
        return p

    def lines_ps(self, text, pp, base, bold):
        """셀 문구: '\\n'마다 문단 하나."""
        return [self.P(pp, self.runs(t, base, bold)) for t in text.split('\n')]

    def tc(self, paras, col, row, w, h, bf, header=False, cs=1, rs=1, valign='CENTER', margin=None):
        l, t = margin or CELL
        c = etree.Element(q('hp', 'tc'), name='', header='1' if header else '0', hasMargin='1', protect='0',
                          editable='0', dirty='1', borderFillIDRef=str(bf))
        sl = etree.SubElement(c, q('hp', 'subList'), id='', textDirection='HORIZONTAL', lineWrap='BREAK', vertAlign=valign,
                              linkListIDRef='0', linkListNextIDRef='0', textWidth='0', textHeight='0', hasTextRef='0', hasNumRef='0')
        for p in paras:
            sl.append(p)
        etree.SubElement(c, q('hp', 'cellAddr'), colAddr=str(col), rowAddr=str(row))
        etree.SubElement(c, q('hp', 'cellSpan'), colSpan=str(cs), rowSpan=str(rs))
        etree.SubElement(c, q('hp', 'cellSz'), width=str(w), height=str(h))
        etree.SubElement(c, q('hp', 'cellMargin'), left=str(l), right=str(l), top=str(t), bottom=str(t))
        return c

    def tbl(self, rows, widths, heights, repeat=False, margin=None):
        l, t = margin or CELL
        self.tid += 1
        tb = etree.Element(q('hp', 'tbl'), id=str(self.tid), zOrder='0', numberingType='TABLE', textWrap='TOP_AND_BOTTOM',
                           textFlow='BOTH_SIDES', lock='0', dropcapstyle='None', pageBreak='CELL',
                           repeatHeader='1' if repeat else '0', rowCnt=str(len(rows)), colCnt=str(len(widths)),
                           cellSpacing='0', borderFillIDRef=str(self.BF['none']), noAdjust='0')
        etree.SubElement(tb, q('hp', 'sz'), width=str(sum(widths)), widthRelTo='ABSOLUTE', height=str(sum(heights)),
                         heightRelTo='ABSOLUTE', protect='0')
        etree.SubElement(tb, q('hp', 'pos'), treatAsChar='1', affectLSpacing='0', flowWithText='1', allowOverlap='0',
                         holdAnchorAndSO='0', vertRelTo='PARA', horzRelTo='COLUMN', vertAlign='TOP', horzAlign='LEFT',
                         vertOffset='0', horzOffset='0')
        etree.SubElement(tb, q('hp', 'outMargin'), left='0', right='0', top='0', bottom='0')
        etree.SubElement(tb, q('hp', 'inMargin'), left=str(l), right=str(l), top=str(t), bottom=str(t))
        for r in rows:
            tr = etree.SubElement(tb, q('hp', 'tr'))
            for cc in r:
                tr.append(cc)
        return tb

    def tbl_run(self, t):
        r = etree.Element(q('hp', 'run'), charPrIDRef=str(self.CH['body']))
        r.append(t)
        return r

    @staticmethod
    def split_w(ratio, total):
        ws = [total * x // sum(ratio) for x in ratio]
        ws[-1] += total - sum(ws)
        return ws

    def ttl_p(self, title, pp='ttl', page_break=False):
        self.tno += 1
        return self.P(self.PA[pp], self.runs('<표 %d> %s' % (self.tno, title), self.CH['ttl'], self.CH['ttl']), page_break)

    # ---------------------------------------------------------------- 블록
    def data_table(self, ratio, align, head, rows, opt, width):
        margin = ROOMY if opt.get('roomy') else CELL
        ws = self.split_w(ratio, width)
        trs, hs = [], []
        allrows = [head] + rows
        for ri, r in enumerate(allrows):
            is_head = ri == 0
            is_tot = opt.get('total') and ri == len(allrows) - 1
            lines = max(est_lines(v, w - 2 * margin[0], 950) for v, w in zip(r, ws))
            h = int(950 * 1.3 * lines) + 2 * margin[1]
            cells = []
            for ci, (v, w) in enumerate(zip(r, ws)):
                pp = self.PA['cC'] if is_head else self.PA['c' + align[ci]]
                base = self.CH['tblB'] if (is_head or is_tot) else self.CH['tbl']
                bf = self.BF['head'] if is_head else self.BF['tot'] if is_tot else self.BF['cell']
                cells.append(self.tc(self.lines_ps(v, pp, base, self.CH['tblB']), ci, ri, w, h, bf, header=is_head, margin=margin))
            trs.append(cells)
            hs.append(h)
        return self.tbl(trs, ws, hs, repeat=True, margin=margin), sum(hs)

    def table(self, b, pb):
        ttl, ratio, align, head, rows, notes, opt = R.table_parts(b)
        if b[0] == 'table':
            out = [self.ttl_p(ttl, page_break=pb)]
            if opt.get('unit'):
                out.append(self.P(self.PA['unit'], self.runs(opt['unit'], self.CH['note'], self.CH['note'])))
            t, _ = self.data_table(ratio, align, head, rows, opt, BODY_W)
            out.append(self.P(self.PA['tblpu' if opt.get('unit') else 'tblp'], [self.tbl_run(t)]))
            return out
        # 【 참고 】 점선 상자 안의 표
        inner_w = BODY_W - 2 * REF_LR
        ps = [self.P(self.PA['refhead'], self.runs('【 참고 】', self.CH['ref'], self.CH['ref'])), self.ttl_p(ttl, 'ttlR')]
        hgt = 1635 + 1710                   # 【 참고 】 머리 + 표 제목 문단 높이
        if opt.get('unit'):
            ps.append(self.P(self.PA['unit'], self.runs(opt['unit'], self.CH['note'], self.CH['note'])))
            hgt += 1330
        t, th = self.data_table(ratio, align, head, rows, opt, inner_w)
        ps.append(self.P(self.PA['tblin'], [self.tbl_run(t)]))
        hgt += th
        for n in notes:
            ps.append(self.P(self.PA['noteR'], self.runs('※ ' + n, self.CH['note'], self.CH['noteB'])))
            hgt += est_lines(n, inner_w, 950) * 1430 + 200
        hgt += 2 * REF_TB
        box = self.tbl([[self.tc(ps, 0, 0, BODY_W, hgt, self.BF['ref'], valign='TOP', margin=(REF_LR, REF_TB))]],
                       [BODY_W], [hgt], margin=(REF_LR, REF_TB))
        return [self.P(self.PA['refp'], [self.tbl_run(box)], pb)]

    def flow(self, b, pb):
        _, title, steps = b
        n = len(steps)
        arrow_w = 1700
        box_w = (BODY_W - arrow_w * (n - 1)) // n
        ws = []
        for i in range(n):
            if i:
                ws.append(arrow_w)
            ws.append(box_w)
        ws[-1] += BODY_W - sum(ws)
        h_name = max(est_lines(s[0], box_w - 2 * 280, 950) for s in steps)
        h_desc = max(est_lines(s[1], box_w - 2 * 280, 950) for s in steps)
        h_own = max(est_lines(s[2], box_w - 2 * 280, 950) for s in steps)
        hs = [int(950 * 1.3 * k) + 2 * CELL[1] for k in (h_name, h_desc, h_own)]
        rows = [[], [], []]
        col = 0
        for i, (name, desc, owner) in enumerate(steps):
            if i:
                rows[0].append(self.tc([self.P(self.PA['cC'], self.runs('▶', self.CH['arrow'], self.CH['arrow']))],
                                       col, 0, arrow_w, sum(hs), self.BF['none'], rs=3, margin=(0, 0)))
                col += 1
            w = ws[col]
            m = (280, CELL[1])
            rows[0].append(self.tc(self.lines_ps(name, self.PA['cC'], self.CH['tblB'], self.CH['tblB']), col, 0, w, hs[0], self.BF['head'], margin=m))
            rows[1].append(self.tc(self.lines_ps(desc, self.PA['cC'], self.CH['tbl'], self.CH['tblB']), col, 1, w, hs[1], self.BF['cell'], margin=m))
            rows[2].append(self.tc(self.lines_ps(owner, self.PA['cC'], self.CH['tbl'], self.CH['tblB']), col, 2, w, hs[2], self.BF['tot'], margin=m))
            col += 1
        return [self.ttl_p(title, page_break=pb), self.P(self.PA['tblp'], [self.tbl_run(self.tbl(rows, ws, hs))])]

    def org(self, b, pb):
        title = b[1] if len(b) > 1 else '조직 구성(안)'
        o = self.c.ORG
        teams = o['teams']
        if len(teams) != 4:
            raise SystemExit('ORG["teams"]는 4개여야 합니다(4열 격자)')
        w = BODY_W // 4
        ws = [w, w, w, BODY_W - 3 * w]
        CH, PA, BF = self.CH, self.PA, self.BF
        T = lambda txt, pp='cC', base='tbl': self.lines_ps(txt, PA[pp], CH[base], CH['tblB'])
        arrow = lambda txt: [self.P(PA['cC'], self.runs(txt, CH['arrow'], CH['arrow']))]
        lh = lambda k: int(950 * 1.3 * k) + 2 * CELL[1]
        rows, hs = [], []

        def row(cells, h):
            rows.append(cells); hs.append(h)

        r = len(rows)
        row([self.tc(T(''), 0, r, ws[0], lh(1), BF['none']),
             self.tc(T('**%s**' % o['top']), 1, r, ws[1] + ws[2], lh(1), BF['box'], cs=2),
             self.tc(T(''), 3, r, ws[3], lh(1), BF['none'])], lh(1))
        r = len(rows); ah = 700
        row([self.tc(arrow('▼'), 0, r, BODY_W, ah, BF['none'], cs=4, margin=(0, 0))], ah)
        main_name, main_sub, duties = o['main']
        main_txt = '\n'.join(['**%s**' % main_name, main_sub] + list(duties))
        (lt, lx), (rt, rx) = o['left'], o['right']
        mh = lh(max(len(duties) + 2, est_lines('**%s**\n%s' % (lt, lx), ws[0] - 1020, 950)))
        r = len(rows)
        row([self.tc(T('**%s**\n%s' % (lt, lx)), 0, r, ws[0], mh, BF['cell']),
             self.tc(T(main_txt), 1, r, ws[1] + ws[2], mh, BF['main'], cs=2),
             self.tc(T('**%s**\n%s' % (rt, rx)), 3, r, ws[3], mh, BF['collab'])], mh)
        r = len(rows)
        row([self.tc(arrow('▼'), 0, r, BODY_W, ah, BF['none'], cs=4, margin=(0, 0))], ah)
        r = len(rows)
        row([self.tc(T(t[0], base='tblB'), i, r, ws[i], lh(1), BF['head']) for i, t in enumerate(teams)], lh(1))
        fl = max(sum(est_lines('◦ ' + f, ws[i] - 1020, 950) for f in t[1]) for i, t in enumerate(teams))
        r = len(rows)
        row([self.tc(T('\n'.join('◦ ' + f for f in t[1]), 'cL'), i, r, ws[i], lh(fl), BF['cell'], valign='TOP')
             for i, t in enumerate(teams)], lh(fl))
        ll = max(1 + sum(est_lines(x, ws[i] - 1020, 950) for x in t[2]) for i, t in enumerate(teams))
        r = len(rows)
        row([self.tc(T('\n'.join(['**연계**'] + list(t[2])), 'cL'), i, r, ws[i], lh(ll), BF['tot'], valign='TOP')
             for i, t in enumerate(teams)], lh(ll))
        r = len(rows)
        row([self.tc(arrow('▲▼'), 0, r, BODY_W, ah, BF['none'], cs=4, margin=(0, 0))], ah)
        bl = max(est_lines(x, ws[0] * 2 - 1020, 950) for x in o['bottom'])
        r = len(rows)
        row([self.tc(T(o['bottom'][0]), 0, r, ws[0] + ws[1], lh(bl), BF['band'], cs=2),
             self.tc(T(o['bottom'][1]), 2, r, ws[2] + ws[3], lh(bl), BF['band'], cs=2)], lh(bl))
        out = [self.ttl_p(title, page_break=pb), self.P(PA['tblp'], [self.tbl_run(self.tbl(rows, ws, hs))])]
        if o.get('note'):
            out.append(self.P(PA['note'], self.runs('※ ' + o['note'], CH['note'], CH['noteB'])))
        return out

    def para(self, b, pb):
        _, k, n, text = b
        s = (n + ' ' if n else '') + text
        if k in ('h1', 'h2'):
            return [self.P(self.PA[k], self.runs(s, self.CH[k], self.CH[k]), pb)]
        base, bold = {'h3': ('body', 'bodyB'), 'h4': ('h4', 'h4B'), 'note': ('note', 'noteB')}[k]
        return [self.P(self.PA[k], self.runs(s, self.CH[base], self.CH[bold]), pb)]

    # ---------------------------------------------------------------- 문서
    def build(self):
        sec = self.sec
        first = sec.findall('hp:p', NS)[0]
        for p in sec.findall('hp:p', NS)[1:]:
            sec.remove(p)
        for e in first.findall('hp:linesegarray', NS):
            first.remove(e)
        for r in first.findall('hp:run', NS)[1:]:
            first.remove(r)
        m = first.find('.//hp:pagePr/hp:margin', NS)
        for k, v in MARGIN.items():
            m.set(k, str(v))
        first.set('paraPrIDRef', str(self.PA['first']))
        first.set('id', self.nid())
        # 쪽 번호 - n -
        pn = etree.SubElement(first, q('hp', 'run'), charPrIDRef=str(self.CH['pno']))
        ctrl = etree.SubElement(pn, q('hp', 'ctrl'))
        etree.SubElement(ctrl, q('hp', 'pageNum'), pos='BOTTOM_CENTER', formatType='DIGIT', sideChar='-')
        # 제목 상자(첫 문단 안)
        th = int(2100 * 1.35) * est_lines(self.c.TITLE, BODY_W, 2100) + 900 * 2
        title = self.tbl([[self.tc([self.P(self.PA['titlecell'], self.runs(self.c.TITLE, self.CH['title'], self.CH['title']))],
                                   0, 0, BODY_W, th, self.BF['title'], margin=(0, 900))]], [BODY_W], [th], margin=(0, 900))
        first.append(self.tbl_run(title))
        # 보고 요지
        ps = [self.P(self.PA['sumhead'], self.runs('【 보고 요지 】', self.CH['sumhead'], self.CH['sumhead']))]
        ps += [self.P(self.PA['sum'], self.runs(n + ' ' + x, self.CH['body'], self.CH['bodyB'])) for n, x in self.c.SUMMARY]
        sl = 1 + sum(est_lines(n + ' ' + x, BODY_W - 2260, 1100) for n, x in self.c.SUMMARY)
        sh = int(1100 * 1.6) * sl + 170 + 620 + 740
        box = self.tbl([[self.tc(ps, 0, 0, BODY_W, sh, self.BF['box'], margin=(1130, 680))]], [BODY_W], [sh], margin=(1130, 680))
        sec.append(self.P(self.PA['box'], [self.tbl_run(box)]))
        # 쪽별 본문
        for i, pg in enumerate(R.pages(self.c)):
            pb = i > 0
            if pg['attach']:
                lab, att = pg['attach']
                lw = int(1100 * 0.95 * len(lab)) + 1400
                lt = self.tbl([[self.tc([self.P(self.PA['cC'], self.runs(lab, self.CH['att'], self.CH['att']))],
                                        0, 0, lw, 1500, self.BF['box'], margin=(400, 200))]], [lw], [1500], margin=(400, 200))
                sec.append(self.P(self.PA['attlab'], [self.tbl_run(lt)], pb))
                sec.append(self.P(self.PA['atttitle'], self.runs(att, self.CH['attT'], self.CH['attT'])))
                pb = False
            for b in pg['blocks']:
                k = b[0]
                if k == 'p':
                    out = self.para(b, pb)
                elif k in ('table', 'ref'):
                    out = self.table(b, pb)
                elif k == 'flow':
                    out = self.flow(b, pb)
                elif k == 'org':
                    out = self.org(b, pb)
                else:
                    raise SystemExit('알 수 없는 블록: %r' % (b,))
                for p in out:
                    sec.append(p)
                pb = False
            if pb:                      # 내용 없는 쪽
                sec.append(self.P(self.PA['h3'], [], True))
        return self.H.finish(), etree.tostring(sec, xml_declaration=True, encoding='UTF-8', standalone=True)


def preview_text(c):
    lines = [c.TITLE] + [R.plain(n + ' ' + x) for n, x in c.SUMMARY]
    for b in c.BLOCKS:
        b = R.norm(b)
        if b[0] == 'p':
            lines.append(R.plain((b[2] + ' ' if b[2] else '') + b[3]))
    return '\r\n'.join(lines)[:1000]


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    c = R.load_content(sys.argv[1])
    out = Path(sys.argv[2])
    with zipfile.ZipFile(BASE) as zin:
        items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    files = {i.filename: d for i, d in items}
    g = Gen(c, files['Contents/header.xml'], files['Contents/section0.xml'])
    header, section = g.build()
    files['Contents/header.xml'] = header
    files['Contents/section0.xml'] = section
    files['Preview/PrvText.txt'] = preview_text(c).encode('utf-8')
    hpf = files['Contents/content.hpf'].decode('utf-8')
    hpf = re.sub(r'<opf:title>.*?</opf:title>|<opf:title/>', '<opf:title>%s</opf:title>' % (
        c.TITLE.replace('&', '&amp;').replace('<', '&lt;')), hpf, count=1)
    files['Contents/content.hpf'] = hpf.encode('utf-8')
    order = ['mimetype'] + [i.filename for i, _ in items if i.filename != 'mimetype']
    with zipfile.ZipFile(out, 'w') as z:
        for name in order:
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), files[name],
                       compress_type=zipfile.ZIP_STORED if name == 'mimetype' else zipfile.ZIP_DEFLATED)
    print('HWPX 저장:', out, '| 표', g.tno)


if __name__ == '__main__':
    main()
