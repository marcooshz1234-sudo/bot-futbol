import unittest

class DespuesDe(unittest.TestCase):
    def test_codigo(self):
        src = open("publicar_telegram.py", encoding="utf-8").read()
        self.assertIn('p.get("despues_de")', src)
        i = src.index('p.get("despues_de")'); j = src.index('control.get("cancelados"', i)
        self.assertIn("continue", src[i:j])

if __name__ == "__main__":
    unittest.main()
