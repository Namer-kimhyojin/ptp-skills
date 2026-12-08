"""한 증빙에 입금 주체가 여럿: 행마다 쪽을 나눈 파일로(split_evidence) + 같은 파일을 여러 행이 쓰면 확인표가 알린다. 값은 모두 가짜."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from append_rows import check
from split_evidence import page_count, split_items

HERE = Path(__file__).resolve().parent
T = HERE.parent / "assets" / "template.xlsx"

try:
    import pymupdf  # noqa: F401
    HAVE = True
except ImportError:
    try:
        import fitz  # noqa: F401
        HAVE = True
    except ImportError:
        try:
            import pypdf  # noqa: F401
            HAVE = True
        except ImportError:
            HAVE = False


def make_pdf(path: Path, n: int) -> None:
    from pypdf import PdfWriter
    w = PdfWriter()
    for i in range(n):
        w.add_blank_page(width=200 + i, height=300)  # 쪽마다 폭을 달리해 어느 쪽인지 알아본다
    with open(path, "wb") as f:
        w.write(f)


def widths(path: Path) -> list[int]:
    from pypdf import PdfReader
    return [int(float(p.mediabox.width)) for p in PdfReader(str(path)).pages]


@unittest.skipUnless(HAVE, "PDF 도구(pymupdf·pypdf) 없음")
class SplitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = self.tmp / "수당지급.pdf"
        make_pdf(self.src, 5)  # 1~2쪽: 위원별 승낙서, 3쪽: 지급 결재문, 4~5쪽: 공통 근거
        base = {"file": str(self.src), "거래일": "2026-08-26", "지급방법": "계좌이체", "세세목": "평가위원 수당",
                "재원": "시비", "근거": "지급 결재문", "확신": "높음"}
        self.items = [dict(base, 지급처="위원A", 합계=273600, pages=[3, 1]),
                      dict(base, 지급처="위원B", 합계=273600, pages=[3, 2]),
                      dict(base, 지급처="(재)OO기관", 합계=52800, 적요="원천징수", pages=[3, 4, 5])]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_each_row_gets_its_own_file_with_its_pages(self):
        out = split_items(self.items, self.tmp / "분리")
        files = [Path(x["file"]) for x in out]
        self.assertEqual(len(set(files)), 3)
        self.assertEqual([widths(f) for f in files], [[202, 200], [202, 201], [202, 203, 204]])
        self.assertTrue(all(x["원본"] == str(self.src) for x in out))
        self.assertEqual(widths(self.src), [200, 201, 202, 203, 204])  # 원본은 그대로

    def test_split_again_uses_the_original(self):
        once = split_items(self.items, self.tmp / "분리")
        twice = split_items(json.loads(json.dumps(once)), self.tmp / "분리")
        self.assertEqual([widths(Path(x["file"])) for x in twice], [[202, 200], [202, 201], [202, 203, 204]])

    def test_pypdf_alone_also_works(self):
        import split_evidence
        orig = split_evidence._mupdf
        split_evidence._mupdf = lambda: None
        try:
            out = split_items(self.items, self.tmp / "분리2")
        finally:
            split_evidence._mupdf = orig
        self.assertEqual([widths(Path(x["file"])) for x in out], [[202, 200], [202, 201], [202, 203, 204]])

    def test_file_name_shows_page_runs_as_ranges(self):
        out = split_items([dict(self.items[2], pages=[3, 1, 2, 4, 5])], self.tmp / "분리")
        self.assertTrue(Path(out[0]["file"]).name.endswith("_3_1-2_4-5.pdf"), out[0]["file"])

    def test_bad_page_is_refused(self):
        with self.assertRaisesRegex(ValueError, "6쪽"):
            split_items([dict(self.items[0], pages=[6])], self.tmp / "분리")
        self.assertEqual(page_count(self.src), 5)

    def run_cli(self, json_path, cwd):
        import os
        import subprocess
        import sys
        env = dict(os.environ, PYTHONUTF8="1")
        r = subprocess.run([sys.executable, str(HERE / "split_evidence.py"), json_path], cwd=cwd, env=env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_relative_json_path_stores_paths_the_next_step_finds(self):
        sub = self.tmp / "incoming"
        sub.mkdir()
        (sub / "items.json").write_text(json.dumps(self.items, ensure_ascii=False), encoding="utf-8")
        self.run_cli("incoming/items.json", self.tmp)  # 다른 폴더에서 상대 경로로
        out = json.loads((sub / "items.json").read_text(encoding="utf-8"))
        for x in out:
            f = Path(x["file"])
            self.assertTrue(f.is_absolute(), f)
            self.assertTrue(f.is_file(), f)

    def test_two_batches_in_one_folder_do_not_overwrite(self):
        other = self.tmp / "다른결재.pdf"
        make_pdf(other, 5)
        a, b = self.tmp / "a.json", self.tmp / "b.json"
        a.write_text(json.dumps(self.items[:1], ensure_ascii=False), encoding="utf-8")
        b.write_text(json.dumps([dict(self.items[0], file=str(other))], ensure_ascii=False), encoding="utf-8")
        self.run_cli(str(a), self.tmp)
        self.run_cli(str(b), self.tmp)
        fa = json.loads(a.read_text(encoding="utf-8"))[0]["file"]
        fb = json.loads(b.read_text(encoding="utf-8"))[0]["file"]
        self.assertNotEqual(fa, fb)
        self.assertTrue(Path(fa).is_file() and Path(fb).is_file())
        self.run_cli(str(a), self.tmp)  # 같은 묶음을 다시 돌리면 같은 파일에 다시 쓴다
        self.assertEqual(json.loads(a.read_text(encoding="utf-8"))[0]["file"], fa)

    def test_items_without_pages_are_left_alone(self):
        it = dict(self.items[0])
        del it["pages"]
        self.assertEqual(split_items([it], self.tmp / "분리"), [it])


class SharedFileCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        shutil.copy(T, self.x)
        f = self.tmp / "수당지급.pdf"
        f.write_bytes(b"pdf")
        base = {"file": str(f), "거래일": "2026-08-26", "지급방법": "계좌이체", "세세목": "평가위원 수당",
                "근거": "지급 결재문", "확신": "높음"}
        self.items = [dict(base, 지급처="위원A", 합계=273600), dict(base, 지급처="(재)OO기관", 합계=26400)]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_one_file_for_several_rows_needs_split(self):
        c = check(self.x, self.items)
        self.assertEqual([x["상태"] for x in c], ["확인 필요", "확인 필요"])
        self.assertIn("증빙 파일을 #2 와 같이 씀", c[0]["사유"])
        self.assertIn("증빙 파일을 #1 와 같이 씀", c[1]["사유"])


if __name__ == "__main__":
    unittest.main()
