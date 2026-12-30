import unittest
from PIL import Image
from app import app, chessboard


class Tests(unittest.TestCase):
    def test_chessboard(self):
        res = chessboard(Image.new("RGB", (100, 100), "white"), 50)
        self.assertEqual(res.getpixel((10, 10)), (255, 255, 255))
        self.assertEqual(res.getpixel((60, 10)), (0, 0, 0))

    def test_page(self):
        self.assertEqual(app.test_client().get("/").status_code, 200)

    def test_wrong_captcha(self):
        r = app.test_client().post("/", data={"captcha": "x"})
        self.assertIn("Неверный код", r.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
