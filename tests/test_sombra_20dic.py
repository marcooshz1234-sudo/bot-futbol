import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sombra as S


class Sombra(unittest.TestCase):
    """20/12: modo sombra. Quitar el margen y los niveles tienen que ser correctos (no decide nada, pero se medirá con esto)."""
    def test_sin_margen_dos_lados(self):
        p = S.sin_margen({"Over 2.5": 1.80, "Under 2.5": 2.00}, "Over 2.5")
        self.assertAlmostEqual(p, (1 / 1.8) / (1 / 1.8 + 1 / 2.0), places=6)

    def test_sin_margen_1x2_y_falta_lado(self):
        p = S.sin_margen({"Home": 2.0, "Draw": 3.4, "Away": 4.0}, "Draw")
        self.assertAlmostEqual(p, (1 / 3.4) / (1 / 2 + 1 / 3.4 + 1 / 4), places=6)
        self.assertIsNone(S.sin_margen({"Over 2.5": 1.8}, "Over 2.5"))
        self.assertIsNone(S.sin_margen({"Home/Draw": 1.3}, "Home/Draw"))

    def test_niveles(self):
        self.assertEqual(S.nivel(0.06, 0.05), "A")
        self.assertEqual(S.nivel(0.30, 0.20), "A?")
        self.assertEqual(S.nivel(0.06, None), "B")
        self.assertEqual(S.nivel(0.01, 0.01), "B")
        self.assertEqual(S.nivel(-0.02, 0.0), "C")

    def test_resultado_mercados(self):
        m = {"gh": 2, "ga": 1, "ch": 6, "ca": 3, "th": 10, "ta": 12, "sh": 4, "sa": 5}
        self.assertTrue(S.resultado(m, "Goals Over/Under", "Over 2.5"))
        self.assertTrue(S.resultado(m, "Both Teams Score", "Yes"))
        self.assertTrue(S.resultado(m, "Home Corners Over/Under", "Over 4.5"))
        self.assertFalse(S.resultado(m, "Corners Over Under", "Over 9.5"))
        self.assertTrue(S.resultado(m, "Shots.1x2", "Away"))
        self.assertTrue(S.resultado(m, "Double Chance", "Home/Draw"))


if __name__ == "__main__":
    unittest.main()
