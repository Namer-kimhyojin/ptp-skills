"""fit_image: 비율 맞춤·남길 쪽·경고·원본 보호. 이미지는 즉석에서 만든 가짜."""
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from PIL import Image

from fit_image import check, crop_box, fit, main


def make(path: Path, w: int, h: int) -> Path:
    im = Image.new("RGB", (w, h), "white")
    im.paste((255, 0, 0), (w - w // 4, 0, w, h))  # 오른쪽 4분의 1은 빨강
    im.save(path)
    return path


class FitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_same_ratio_no_crop(self):
        self.assertEqual(crop_box(2720, 1530, 16 / 9, "center"), (0, 0, 2720, 1530))

    def test_wide_to_portrait_keep_right(self):
        src = make(self.d / "a.png", 2720, 1530)
        r = fit(src, "4:5", self.d / "out.png", width=1080, keep="right")
        self.assertEqual(r["out_size"], [1080, 1350])
        self.assertTrue(r["cropped"])
        self.assertTrue(r["warnings"])  # 좌우를 크게 잘라 냄
        with Image.open(self.d / "out.png") as im:
            self.assertEqual(im.getpixel((1079, 10)), (255, 0, 0))  # 오른쪽 빨강이 남음
        with Image.open(r["preview"]) as pv:
            self.assertEqual(pv.width, 360)

    def test_tall_to_wide_crops_top_bottom(self):
        src = make(self.d / "b.png", 1000, 1000)
        r = fit(src, "16:9", self.d / "w.png")
        self.assertEqual(r["out_size"], [1000, 562])
        self.assertIn("위아래", r["warnings"][0])

    def test_upscale_warns(self):
        src = make(self.d / "s.png", 400, 300)
        r = fit(src, "4:3", self.d / "big.png", width=1200)
        self.assertEqual(r["out_size"], [1200, 900])
        self.assertTrue(any("늘렸" in w for w in r["warnings"]))

    def test_check(self):
        src = make(self.d / "c.png", 1920, 1080)
        self.assertTrue(check(src, "16:9")["ok"])
        self.assertFalse(check(src, "4:5")["ok"])

    def test_refuses_overwrite(self):
        src = make(self.d / "o.png", 100, 100)
        with self.assertRaises(SystemExit):
            main([str(src), "--ratio", "1:1", "--out", str(src)])

    def test_cli_default_name(self):
        src = make(self.d / "원본.png", 300, 200)
        buf = StringIO()
        with redirect_stdout(buf):
            main([str(src), "--ratio", "1:1"])
        r = json.loads(buf.getvalue())
        self.assertTrue(r["out"].endswith("원본_맞춤.png"))
        self.assertEqual(r["out_size"], [200, 200])


if __name__ == "__main__":
    unittest.main()
