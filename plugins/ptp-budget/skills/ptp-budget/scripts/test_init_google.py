"""google: 빈 구글 시트에 붙여넣을 메뉴 스크립트(사업 정보 내장) + 설치 안내. 값은 모두 가짜."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from init_workbook import create_google, google_project, check_setup
from test_init import SETUP

NODE = shutil.which("node")
SCRIPT = Path(__file__).with_name("init_workbook.py")


class GoogleProjectTest(unittest.TestCase):
    def test_project_fields(self):
        p = google_project(SETUP, check_setup(SETUP))
        self.assertEqual(p["사업명"], "OO 지원 사업")
        self.assertEqual(p["기간"], ["2026-03-01", "2026-12-31"])
        self.assertEqual(p["제목"], "■ OO 지원 사업 (2026년도)")
        self.assertIn("사업기간 : 2026. 3. 1. ~ 2026. 12. 31. (10개월)", p["기간문구"])
        self.assertIn("(국비) 60백만원", p["사업비문구"])
        self.assertEqual(p["재원"], ["국비", "시비"])
        self.assertEqual(p["재원예산"], {"국비": 60_000_000, "시비": 40_000_000})  # 요약 시트 재원별 표의 예산
        self.assertEqual(p["지급방법"], ["세금계산서", "계좌이체", "카드", "지로"])  # 양식의 지급방법 목록
        self.assertEqual([x["세세목"] for x in p["lines"]][:2], ["행사 대행", "장소 임차"])
        self.assertEqual(p["lines"][0]["예산"], 50_000_000)


class CreateGoogleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_outputs(self):
        res = create_google(SETUP, self.tmp / "구글")
        gs, guide = Path(res["gas"]), Path(res["guide"])
        self.assertEqual((gs.name, guide.name), ("사업비메뉴.gs", "구글_설치안내.md"))
        s = gs.read_text(encoding="utf-8")
        for need in ("function onOpen(", "function sheetPlan(", "var PROJECT = "):
            self.assertIn(need, s)
        g = guide.read_text(encoding="utf-8")
        self.assertIn("개인정보", g.split("\n## ")[0])  # 맨 앞 경고
        self.assertIn("OO 지원 사업", g)
        self.assertNotIn("{엑셀}", g)
        self.assertNotIn("Google 스프레드시트로 저장", g)  # 엑셀을 올려 바꾸지 않는다
        self.assertEqual(res["lines"], 6)
        self.assertFalse(list(self.tmp.rglob("*.xlsx")))  # 엑셀은 만들지 않는다

    def test_problems_stop(self):
        with self.assertRaises(ValueError):
            create_google(dict(SETUP, 사업명=""), self.tmp)
        self.assertFalse((self.tmp / "사업비메뉴.gs").exists())

    def test_refuses_to_overwrite(self):
        create_google(SETUP, self.tmp)
        with self.assertRaises(FileExistsError):
            create_google(SETUP, self.tmp)

    @unittest.skipUnless(NODE, "node 없음")
    def test_script_builds_plan_in_node(self):
        """파이썬이 넣은 PROJECT 로 시트 계획이 실제로 만들어진다(이름·합계 행)."""
        gs = Path(create_google(SETUP, self.tmp)["gas"])
        js = self.tmp / "run.js"
        js.write_text("const fs=require('fs'),vm=require('vm');const c={};vm.createContext(c);"
                      f"vm.runInContext(fs.readFileSync({json.dumps(str(gs))},'utf8'),c);"
                      "const p=c.sheetPlan(c.PROJECT);const st=p[1];"
                      "console.log(JSON.stringify({names:p.map(s=>s.name),total:st.rows[15][0],e16:st.rows[15][4].f}));",
                      encoding="utf-8")
        r = subprocess.run([NODE, str(js)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout)
        self.assertEqual(got["names"], ["요약", "집행현황", "집행내역", "예산근거", "_구성"])
        self.assertEqual((got["total"], got["e16"]), ("합 계", "=E11+E15"))

    def test_cli(self):
        st = self.tmp / "setup.json"
        st.write_text(json.dumps(SETUP, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPT), "google", str(st), str(self.tmp / "out")],
                           capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("사업비메뉴.gs", r.stdout)
        self.assertIn("구글_설치안내.md", r.stdout)
        self.assertTrue((self.tmp / "out" / "사업비메뉴.gs").exists())

    def test_create_has_no_google_flag(self):
        st = self.tmp / "setup.json"
        st.write_text(json.dumps(SETUP, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPT), "create", str(st), str(self.tmp / "a.xlsx"), "--google"],
                           capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
        self.assertNotEqual(r.returncode, 0)  # 엑셀 올리기 방식은 없앰


if __name__ == "__main__":
    unittest.main()
