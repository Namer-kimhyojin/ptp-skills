"""python -m unittest scripts/test_build.py (ptp-local 폴더에서 실행)"""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
import openpyxl

HERE = Path(__file__).resolve().parent
B = '재단운영비 – 일반운영비 - 여비교통비'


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
            self.assertEqual(dict(s['people']), {'김철수': 50000, '홍길동': 20000})
            self.assertEqual(s['budgets'], [['재단운영비-여비교통비', 70000]])
            ws = openpyxl.load_workbook(d / 'o.xlsx').active
            self.assertIn('10월 시내출장비 상세내역', ws['A1'].value)
            r = subprocess.run([sys.executable, str(HERE / 'make_draft.py'), str(d / 's.json'), str(d / 'o.hwp')], capture_output=True, text=True, encoding='utf-8')
            self.assertIn('금70,000원(금칠만원)', r.stdout, r.stderr)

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


if __name__ == '__main__':
    unittest.main()
