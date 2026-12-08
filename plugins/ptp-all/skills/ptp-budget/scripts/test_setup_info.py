"""처음 설정: 사업정보·원장 고르기·재단계정 기준. 값은 모두 가짜."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import accounts
from init_workbook import check_setup, create, create_google, report
from test_init import SETUP

STD = [{"이름": "회의행사비", "설명": "사업관련 회의·행사 개최 경비, 회의 다과 및 음식물"},
       {"이름": "전문가 활용비", "설명": "자문, 평가수당 등"},
       {"이름": "여비교통비", "설명": "국내외 출장 여비"},
       {"이름": "위탁용역비", "설명": "대행사업 일부를 제3자에게 위탁"}]


def setup(**kw):
    s = copy.deepcopy(SETUP)
    s.update(kw)
    return s


class LedgerChoiceTest(unittest.TestCase):
    def test_ledger_choice_must_be_google_or_excel(self):
        self.assertIn("원장은 google 또는 excel (지금: 'drive')", check_setup(setup(원장="drive"))["problems"])
        self.assertEqual(check_setup(setup(원장="google"))["problems"], [])

    def test_create_refuses_other_ledger(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "구글 원장"):
                create(setup(원장="google"), Path(d) / "a.xlsx")
            with self.assertRaisesRegex(ValueError, "엑셀 원장"):
                create_google(setup(원장="excel"), Path(d) / "g")
            self.assertFalse((Path(d) / "a.xlsx").exists())

    def test_create_also_allows(self):
        with tempfile.TemporaryDirectory() as d:
            create(setup(원장="google"), Path(d) / "a.xlsx", also=True)
            self.assertTrue((Path(d) / "a.xlsx").exists())

    def test_info_shown_in_report(self):
        s = setup(원장="google", 사업정보={"주관부서": "OO팀", "정산시스템": "e나라도움"})
        r = report(s, check_setup(s))
        self.assertIn("원장: 구글 시트+드라이브", r)
        self.assertIn("사업정보: 주관부서 OO팀 · 정산시스템 e나라도움", r)

    def test_bad_shapes_are_problems_not_crashes(self):
        self.assertIn("사업정보는 {이름: 값} 모양 (지금: 'OO팀')", check_setup(setup(사업정보="OO팀"))["problems"])
        self.assertIn("원장은 google 또는 excel (지금: ['google'])", check_setup(setup(원장=["google"]))["problems"])
        p = check_setup(setup(계정기준=5))["problems"]
        self.assertTrue(any(x.startswith("재단계정 기준을 읽지 못함") for x in p), p)

    def test_no_ledger_is_note_not_problem(self):
        s = setup()
        chk = check_setup(s)
        self.assertEqual(chk["problems"], [])
        self.assertIn("원장: 정하지 않음", report(s, chk))


class AccountStandardTest(unittest.TestCase):
    def test_account_not_in_standard_is_problem(self):
        s = setup(계정기준=STD)
        s["비목표"][4]["재단계정"] = "회의비"
        self.assertIn("5번 줄 '회의비': 재단계정 '회의비' 이(가) 재단 기준에 없음", check_setup(s)["problems"])

    def test_account_with_wildcard_is_problem(self):
        s = setup()
        s["비목표"][0]["재단계정"] = "회의*"  # SUMIFS 가 '회의'로 시작하는 모든 계정을 더함
        p = check_setup(s)["problems"]
        self.assertTrue(any("재단계정 '회의*'" in x and "*·?·~" in x for x in p), p)

    def test_spacing_difference_is_same_account(self):
        s = setup(계정기준=STD)
        s["비목표"][4]["재단계정"] = "전문가활용비"
        self.assertEqual(check_setup(s)["problems"], [])

    def test_missing_standard_file_is_problem(self):
        p = check_setup(setup(계정기준="없는파일.json"))["problems"]
        self.assertTrue(any(x.startswith("재단계정 기준을 읽지 못함") for x in p), p)

    def test_broken_standard_file_is_problem(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "std.json"
            f.write_text("{", encoding="utf-8")
            p = check_setup(setup(계정기준=str(f)))["problems"]
            self.assertTrue(any(x.startswith("재단계정 기준을 읽지 못함") for x in p), p)

    def test_standard_file_json(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "std.json"
            f.write_text(json.dumps({"계정": STD}, ensure_ascii=False), encoding="utf-8")
            self.assertEqual([x["이름"] for x in accounts.load(f)], [x["이름"] for x in STD])

    def test_empty_account_gets_suggestion(self):
        s = setup(계정기준=STD)
        s["비목표"][0]["세세목"] = "평가위원 수당"
        chk = check_setup(s)
        self.assertIn("1번 줄 '평가위원 수당': 재단계정 비어 있음 → 추천: 전문가 활용비", chk["account_notes"])
        self.assertIn("재단계정 추천(사용자 확인)", report(s, chk))

    def test_suggest_ranks_by_shared_words(self):
        self.assertEqual(accounts.suggest("회의 식대 및 다과", STD), ["회의행사비"])
        self.assertEqual(accounts.suggest("관내외 출장", STD), ["여비교통비"])
        self.assertEqual(accounts.suggest("무관한 이름", STD), [])


if __name__ == "__main__":
    unittest.main()
