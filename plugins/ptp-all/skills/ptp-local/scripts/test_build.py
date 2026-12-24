"""python -m unittest scripts/test_build.py (ptp-local 폴더에서 실행)"""
import json, subprocess, sys, tempfile, unittest, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import openpyxl

HERE = Path(__file__).resolve().parent
B = '재단운영비 – 일반운영비 - 여비교통비'
O = '재단운영비 - 일반운영비 - 여비교통비'
P = '수탁사업 - {} - 직접비 - 여비교통비'.format


def row(no, title, name, day, a, b, place='포항시청', budget=B, note='업무협의'):
    return f'○○팀-{no}|[외근]{title}(2026.{day}/{place}),{note}|○○팀|{name}|2026.{day} {a} ~ 2026.{day} {b}|{note}|{place}|{budget}|홍길동'


ROWS = [
    row(1, '김철수', '김철수', '10.06', '10:00', '13:59'),
    row(2, '김철수', '김철수', '10.07', '10:00', '14:00'),            # 점심 포함 4시간
    row(3, '김철수', '김철수', '10.08', '09:00', '11:00', budget='재단운영비_여비교통비'),            # 같은 날 합산 4시간
    row(4, '김철수', '김철수', '10.08', '14:00', '16:00'),
    row(5, '김철수,홍길동', '김철수 / 홍길동', '10.12', '14:00', '16:00'),
    row(6, '김철수', '홍길동', '10.13', '14:00', '16:00', budget=B.replace('여비교통비', '업무추진비')),
]


class BuildTest(unittest.TestCase):
    def run_build(self, d, *extra, ok=True):
        (d / 'rows.txt').write_text('\n'.join(ROWS), encoding='utf-8')
        r = subprocess.run([sys.executable, str(HERE / 'build.py'), str(d / 'rows.txt'), str(d / 'o.xlsx'), '--start', '2026-10-01',
                            '--end', '2026-10-31', '--manual', '--summary', str(d / 's.json'), *extra], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def test_amounts_and_draft(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self.run_build(d, '--passengers', '○○팀-5=김철수')
            s = json.loads((d / 's.json').read_text(encoding='utf-8'))
            self.assertEqual([(p['name'], p['under'], p['over'], p['amount']) for p in s['people']], [('김철수', 1, 2, 50000), ('홍길동', 2, 0, 20000)])
            self.assertEqual(s['budgets'], [{'name': O, 'amount': 70000}])
            ws = openpyxl.load_workbook(d / 'o.xlsx').active
            self.assertIn('10월 시내출장비 상세내역', ws['A1'].value)
            out = self.draft(d, s)[0]
            self.assertIn('금70,000원(금칠만원)', out)
            self.assertIn('1 | 김철수 | 1 | 2 | 50,000', out)
            self.assertIn('합  계 (2명) | 3 | 2 | 70,000', out)

    def draft(self, d, s, ok=True):
        (d / 's.json').write_text(json.dumps(s, ensure_ascii=False), encoding='utf-8')
        r = subprocess.run([sys.executable, str(HERE / 'make_draft.py'), str(d / 's.json'), str(d / 'o.hwpx')], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        if not ok:
            return r.stderr, []
        with zipfile.ZipFile(d / 'o.hwpx') as z:
            self.assertEqual((z.infolist()[0].filename, z.infolist()[0].compress_type), ('mimetype', 0))
            xml = z.read('Contents/section0.xml').decode('utf-8')
        self.assertNotIn('{{', xml)
        q = '{http://www.hancom.co.kr/hwpml/2011/paragraph}'
        tables = list(ET.fromstring(xml).iter(q + 'tbl'))
        for t in tables[-2:]:  # 칸이 빠지거나 겹치지 않고 폭이 맞는지
            seen, width = set(), {}
            for c in t.iter(q + 'tc'):
                a, sp, sz = c.find(q + 'cellAddr'), c.find(q + 'cellSpan'), c.find(q + 'cellSz')
                for y in range(int(sp.get('rowSpan'))):
                    for x in range(int(sp.get('colSpan'))):
                        k = int(a.get('rowAddr')) + y, int(a.get('colAddr')) + x
                        self.assertNotIn(k, seen); seen.add(k)
                    width[int(a.get('rowAddr')) + y] = width.get(int(a.get('rowAddr')) + y, 0) + int(sz.get('width'))
            self.assertEqual(len(seen), int(t.get('rowCnt')) * int(t.get('colCnt')))
            self.assertEqual(set(width.values()), {int(t.find(q + 'sz').get('width'))})
        return r.stdout, tables[-2:]

    def test_draft_many_people(self):
        people = [dict(dept='○○팀' if i < 20 else '△△팀', name=f'직원{i}', under=i % 3, over=i % 4, amount=10000 * (i % 3) + 20000 * (i % 4)) for i in range(45)]
        total = sum(p['amount'] for p in people)
        s = dict(team='○○팀·△△팀', start='2026-11-01', end='2027-01-31', total=total, rate=dict(hours=4, under=10000, over=20000), people=people,
                 budgets=[dict(name=P('A&B <공동> 연구개발사업 아주 긴 이름의 수탁사업 실증 지원'), amount=total - 10000), dict(name=O, amount=10000)])
        with tempfile.TemporaryDirectory() as t:
            out, (tbl, _) = self.draft(Path(t), s)
            self.assertEqual((tbl.get('rowCnt'), tbl.get('repeatHeader')), ('47', '1'))
            self.assertIn('45 | △△팀 | 직원44 | 2 | - | 20,000', out)
            self.assertIn('2026년 11월~2027년 1월', out)
            self.assertIn('A&B <공동>', out)
            people[0]['amount'] += 10000
            self.assertIn('지급액이 다름', self.draft(Path(t), s, ok=False)[0])

    def test_no_passenger(self):
        with tempfile.TemporaryDirectory() as t:
            self.run_build(Path(t), '--passengers', '○○팀-5=없음')
            s = json.loads((Path(t) / 's.json').read_text(encoding='utf-8'))
            self.assertEqual(s['total'], 80000)

    def test_passenger_must_be_confirmed(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertIn('동승자 확인이 안 된', self.run_build(Path(t), ok=False))

    def test_check_lists_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            out = self.run_build(Path(t), '--check')
            self.assertIn('인원이 다른 기안: 1건', out)
            self.assertIn('동승 기안: 1건', out)

    def test_dept_filter(self):
        other = row(9, '이영희', '이영희', '10.14', '14:00', '16:00').replace('|○○팀|', '|△△팀|')
        ROWS.append(other)
        try:
            with tempfile.TemporaryDirectory() as t:
                self.assertIn('소속이 여러 개임', self.run_build(Path(t), '--passengers', 'default', ok=False))
                self.assertIn('[0] 소속이 여러 개임', self.run_build(Path(t), '--check'))
                self.run_build(Path(t), '--passengers', 'default', '--dept', '△△팀')
                s = json.loads((Path(t) / 's.json').read_text(encoding='utf-8'))
                self.assertEqual((s['team'], s['total']), ('△△팀', 10000))
        finally:
            ROWS.pop()

    def budget(self, raws, *extra, ok=True):
        old = list(ROWS)
        ROWS[:] = [row(i, '김철수', '김철수', f'10.{i:02d}', '10:00', '12:00', budget=b) for i, b in enumerate(raws, 1)]
        try:
            with tempfile.TemporaryDirectory() as t:
                out = self.run_build(Path(t), *extra, ok=ok)
                f = Path(t) / 's.json'
                return out, [[b['name'], b['amount']] for b in json.loads(f.read_text(encoding='utf-8'))['budgets']] if f.exists() else None
        finally:
            ROWS[:] = old

    def test_budget_same_project(self):
        _, b = self.budget(['수탁사업 - 그린바이오 벤처캠퍼스 조성사업 - 직접비 - 여비교통비', '수탁사업-2026년 그린바이오벤처캠퍼스 조성-직접비-여비교통비',
                            "그린바이오 벤처캠퍼스 조성사업('26)_여비교통비", '재단 운영비-일반운영비-여비 교통비'])
        self.assertEqual(b, [[O, 10000], [P('그린바이오 벤처캠퍼스 조성사업'), 30000]])

    def test_budget_typo_needs_decision(self):
        r = ['수탁사업 - 그린바이오 벤처캠퍼스 조성사업 - 직접비 - 여비교통비', '수탁사업 - 그린바이오 벤쳐캠퍼스 조성사업 - 직접비 - 여비교통비']
        self.assertIn('확인 필요: 1쌍', self.budget(r, ok=False)[0])
        self.assertEqual(self.budget(r, '--budget', '그린바이오 벤쳐캠퍼스 조성사업=그린바이오 벤처캠퍼스 조성사업')[1], [[P('그린바이오 벤처캠퍼스 조성사업'), 20000]])
        self.assertEqual(len(self.budget(r, '--budget', '그린바이오 벤쳐캠퍼스 조성사업=별개')[1]), 2)

    def test_budget_phase_and_year(self):
        self.assertIn('확인 필요: 1쌍', self.budget(['수탁사업-로봇 실증 1단계-직접비-여비교통비', '수탁사업-로봇 실증 2단계-직접비-여비교통비'], ok=False)[0])
        r = ['수탁사업-2026년 로봇 실증사업-직접비-여비교통비', '수탁사업-2027년 로봇 실증사업-직접비-여비교통비']
        self.assertIn('연도가 여럿: 1건', self.budget(r, ok=False)[0])
        self.assertEqual(self.budget(r, '--budget', '로봇 실증사업=연도통합')[1], [[P('로봇 실증사업'), 20000]])
        self.assertEqual([x[0] for x in self.budget(r, '--budget', '로봇 실증사업=연도별')[1]], [P('로봇 실증사업(26)'), P('로봇 실증사업(27)')])

    def test_budget_unknown(self):
        r = ['수탁사업 - 직접비 - 여비교통비', '']
        self.assertIn('알 수 없음: 2건', self.budget(r, ok=False)[0])
        self.assertEqual(self.budget(r, '--budget', '○○팀-1=로봇 실증사업; ○○팀-2=재단운영비')[1], [[O, 10000], [P('로봇 실증사업'), 10000]])

    def test_same_day_budget_clash(self):
        old = list(ROWS)
        ROWS[:] = [row(1, '김철수', '김철수', '10.06', '10:00', '12:00'), row(2, '김철수', '김철수', '10.06', '14:00', '16:00', budget='수탁사업-로봇 실증사업-직접비-여비교통비')]
        try:
            with tempfile.TemporaryDirectory() as t:
                self.assertIn('같은 날 예산이 다른 외근: 1건', self.run_build(Path(t), '--check'))
                self.assertIn('--pay-from', self.run_build(Path(t), ok=False))
                self.run_build(Path(t), '--pay-from', '○○팀-2')
                self.assertEqual(json.loads((Path(t) / 's.json').read_text(encoding='utf-8'))['budgets'], [{'name': P('로봇 실증사업'), 'amount': 20000}])
        finally:
            ROWS[:] = old


if __name__ == '__main__':
    unittest.main()
