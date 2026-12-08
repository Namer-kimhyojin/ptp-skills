"""rcms_match.py 단위 시험. 실행: python -m unittest test_rcms_match"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rcms_match import budget_items, load_map, match, typo_hints

HERE = Path(__file__).resolve().parent
CARDS = [
    {"승인번호": "73948896", "사용일자": "2026.12.03", "가맹점": "광스시", "사용금액": "250,000",
     "공급금액": "227,273", "부가세액": "22,727", "상태": "미등록", "분할등록가능": True},
    {"승인번호": "71066397", "사용일자": "2026.12.02", "가맹점": "부부당", "사용금액": "23,700", "상태": "미등록"},
    {"승인번호": "76138145", "사용일자": "2026.11.30", "가맹점": "듀플릿　클래식", "사용금액": "44,800",
     "상태": "동일과제등록", "분할등록가능": False},
    {"승인번호": "70498337", "사용일자": "2026.11.20", "가맹점": "포항맛찬들", "사용금액": "180,500", "상태": "미등록"},
]
REG = [{"등록일시": "2026.12.07 16:57:13", "사용일자": "2026.11.25", "진행상태": "사용등록", "사용금액": "250,000",
        "거래처명": "장룡민물장어나라", "품목": "사업주친비"}]
MAP = {"사업추진비": {"rcms": "연구활동비>회의비", "세세목": "회의 식대 및 다과"}, "회의비": "연구활동비>회의비"}


def e(**kw):
    base = {"증빙구분": "카드", "예산과목": "직접비-사업추진비", "품목": "운영 협의 중식"}
    base.update(kw)
    return base


class MatchTest(unittest.TestCase):
    def run_match(self, entries, cards=CARDS, reg=REG):
        return match(entries, cards, reg, load_map_dict(MAP), "2026-12-09")

    def test_card_found_by_approval(self):
        r = self.run_match([e(승인번호="73948896", 집행일자="2026-12-03", 금액=250000, 거래처="광스시")])
        row = r["건"][0]
        self.assertEqual(row["상태"], "짝 찾음")
        self.assertEqual(row["추천 항목"], "연구활동비>회의비")

    def test_card_missing_and_no_substitute(self):
        r = self.run_match([e(승인번호="78203634", 집행일자="2024-08-01", 금액=125000, 거래처="딸기밭")])
        self.assertEqual(r["건"][0]["상태"], "카드 내역 없음")

    def test_fallback_candidate_by_date_amount_vendor(self):
        r = self.run_match([e(승인번호="", 집행일자="2026-12-02", 금액=23700, 거래처="부부당")])
        self.assertEqual(r["건"][0]["상태"], "짝 찾음")
        self.assertIn("확인 필요", r["건"][0]["메모"])

    def test_already_registered_card_and_list(self):
        r = self.run_match([e(승인번호="76138145", 집행일자="2026-11-30", 금액=44800, 거래처="듀플릿 클래식"),
                            e(증빙구분="전자세금계산서", 집행일자="2026-11-25", 금액=250000, 거래처="장룡민물장어나라")])
        self.assertEqual([x["상태"] for x in r["건"]], ["이미 등록", "이미 등록"])

    def test_amount_mismatch(self):
        r = self.run_match([e(승인번호="73948896", 집행일자="2026-12-03", 금액=25000, 거래처="광스시")])
        self.assertEqual(r["건"][0]["상태"], "금액 다름")

    def test_leftover_cards_and_late_warning(self):
        r = self.run_match([e(승인번호="73948896", 집행일자="2026-12-03", 금액=250000, 거래처="광스시")])
        left = {c["승인번호"]: c for c in r["증빙 없는 미등록 카드"]}
        self.assertEqual(set(left), {"71066397", "70498337"})
        self.assertEqual(left["70498337"]["경과일"], 19)
        self.assertIn("지연사유서", left["70498337"]["경고"])
        self.assertEqual(left["71066397"]["경과일"], 7)  # 기준 7일 이상이면 경고
        r2 = match([], CARDS, [], {}, "2026-12-04")
        self.assertEqual([c["경고"] for c in r2["증빙 없는 미등록 카드"] if c["승인번호"] == "71066397"], [""])

    def test_typos(self):
        terms = ["사업추진비", "회의비"]
        self.assertEqual(typo_hints("(1) 사업주친비", terms), ["'사업주친비' → '사업추진비'?"])
        self.assertEqual(typo_hints("사업추진비 회의비", terms), [])
        r = self.run_match([e(승인번호="73948896", 집행일자="2026-12-03", 금액=250000, 거래처="광스시",
                              품목="사업주친비")])
        self.assertIn("오타", r["건"][0]["메모"])
        self.assertEqual(len(r["등록된 품목 오타 의심"]), 1)

    def test_no_mapping_and_no_cards(self):
        r = match([e(예산과목="홍보비", 승인번호="1", 집행일자="2026-12-03", 금액=1)], [], [], {}, "2026-12-09")
        self.assertEqual(r["건"][0]["상태"], "카드 내역 미확인")
        self.assertIn("항목 대응 없음", r["건"][0]["메모"])


def load_map_dict(d):
    tmp = Path(tempfile.mkdtemp()) / "m.json"
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return load_map(str(tmp))


class BudgetTest(unittest.TestCase):
    def test_convert(self):
        entries = [e(PDF파일명="a.pdf", 집행일자="2026.12.03", 금액="250,000", 공급가액=227273, 부가세=22727,
                     거래처="광스시", RCMS등록="성공"),
                   e(예산과목="홍보비", 집행일자="2026-12-02", 금액=1000, RCMS등록="실패")]
        items, problems = budget_items(entries, load_map_dict(MAP), only_success=True)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["세세목"], "회의 식대 및 다과")
        self.assertEqual(items[0]["지급방법"], "카드")
        self.assertEqual(items[0]["합계"], 250000)
        self.assertEqual(items[0]["거래일"], "2026-12-03")
        items, problems = budget_items(entries, load_map_dict(MAP))
        self.assertEqual(len(problems), 1)
        self.assertEqual(items[1]["확신"], "낮음")

    def test_cli(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "e.json").write_text(json.dumps([e(승인번호="73948896", 집행일자="2026-12-03", 금액=250000,
                                                   거래처="광스시")], ensure_ascii=False), encoding="utf-8")
        (tmp / "c.json").write_text(json.dumps(CARDS, ensure_ascii=False), encoding="utf-8")
        p = subprocess.run([sys.executable, str(HERE / "rcms_match.py"), "match", str(tmp / "e.json"),
                            "--cards", str(tmp / "c.json"), "--today", "2026-12-09"], capture_output=True)
        out = p.stdout.decode("utf-8")
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        self.assertIn("짝 찾음 1건", out)


if __name__ == "__main__":
    unittest.main()
