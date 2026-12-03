"""03/12 (Marcos: «que meta esos partidos también, solo para Threads»): Copa contra un equipo pequeño sin datos."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import threads_locas as T  # noqa: E402


class CopaThreads(unittest.TestCase):
    def test_lado_de(self):
        self.assertEqual(T.lado_de("Match Winner", "Away"), "away")
        self.assertEqual(T.lado_de("Total - Away", "Over 1.5"), "away")
        self.assertEqual(T.lado_de("Corners 1x2", "Home"), "home")
        self.assertEqual(T.lado_de("To Score In Both Halves By Teams", "Away"), "away")
        self.assertIsNone(T.lado_de("Goals Over/Under", "Over 2.5"))
        self.assertIsNone(T.lado_de("Double Chance", "Draw/Away"))
        self.assertEqual(T.lado_de("Home Player Shots Total", "Over 6.5"), "home")

    def test_solo_el_lado_con_datos_y_cuota_tope(self):
        src = (Path(__file__).resolve().parent.parent / "threads_locas.py").read_text(encoding="utf-8")
        self.assertIn('ok = a / na >= implicita or c <= COPA_CUOTA_MAX', src)
        self.assertIn('if lado == "home" and na >= P.MIN_PARTIDOS and nb < P.MIN_PARTIDOS:', src)
        self.assertEqual(T.COPA_CUOTA_MAX, 1.80)


if __name__ == "__main__":
    unittest.main()
