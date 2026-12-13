import unittest
import verdes_auto as V

class Cada4(unittest.TestCase):
    def test_separacion(self):
        self.assertEqual(V.SEPARACION, 4)   # 13/12 (Marcos): verdes de Telegram cada 4 min

if __name__ == "__main__":
    unittest.main()
