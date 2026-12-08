import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path

import build_gas
from budget_model import Category, evidence_relpath, payee_key, safe_folder, slug

NODE = shutil.which("node")
NAMES = ["㈜가나식당", "(주) 다라 / 상사", "International Conference Services Ltd", "한빛-123 (유)",
         "회의 식대 및 다과", "국내/여비", "행사 : 대행*", "  공백   많음 ", "Café 가-나 (재)"]


class BundleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_bundle_is_one_plain_script(self):
        s = build_gas.bundle()
        for need in ("function onOpen(", "function saveEntry(", "function slug(", "var SIDEBAR_HTML = "):
            self.assertIn(need, s)
        self.assertNotRegex(s, r"(?m)^\s*(import|export)\s")
        self.assertIn('data-mode=\\"entry\\"', s)  # 증빙 올리기 모드 바꿈에 쓰는 표시가 문자열 안에 그대로

    @unittest.skipUnless(NODE, "node 없음")
    def test_bundle_parses_in_node(self):
        p = build_gas.write(self.tmp / "사업비메뉴.gs")
        js = self.tmp / "b.js"
        shutil.copy(p, js)
        r = subprocess.run([NODE, "--check", str(js)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)

    @unittest.skipUnless(NODE, "node 없음")
    def test_names_match_python(self):
        """시트 메뉴가 만드는 폴더·파일 이름 = 파이썬(로컬 엑셀판) 규칙."""
        cat = Category("회의 식대 및 다과", "경비", "간접비/운영", 2, 3)
        cases = [[n, slug(n), payee_key(n), safe_folder(n)] for n in NAMES]
        want_name = str(evidence_relpath(cat, 12, date(2026, 3, 15), "㈜가나식당", 84000, ".PDF"))
        lib = (build_gas.GOOGLE / "lib.js").read_text(encoding="utf-8")
        js = lib + "\nconsole.log(JSON.stringify({cases: %s.map(function (n) { return [n, slug(n), payeeKey(n), safeFolder(n)]; }), " \
                   "path: evidenceFolder({비목: '간접비/운영', 세세목: '회의 식대 및 다과', 비목순번: 2, 세세목순번: 3}).concat(" \
                   "[evidenceName(12, '2026-03-15', '회의 식대 및 다과', '㈜가나식당', 84000, '.PDF')]).join('/')}));" % json.dumps(NAMES, ensure_ascii=False)
        f = self.tmp / "names.js"
        f.write_text(js, encoding="utf-8")
        r = subprocess.run([NODE, str(f)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout)
        self.assertEqual(got["cases"], cases)
        self.assertEqual(got["path"], want_name)


if __name__ == "__main__":
    unittest.main()
