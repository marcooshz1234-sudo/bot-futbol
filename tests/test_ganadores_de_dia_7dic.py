"""07/12 (Marcos): GANADORES como el «LUNES | WINNERS» de max.analista_: de día y con el día en el título."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ganadores_win as G  # noqa: E402


class GanadoresDeDia(unittest.TestCase):
    def test_horas_de_dia(self):
        self.assertTrue(all(9 <= h <= 20 for h, _ in G.HORAS))

    def test_titulo_con_el_dia(self):
        src = (Path(__file__).resolve().parent.parent / "ganadores_win.py").read_text(encoding="utf-8")
        self.assertIn('f"🏆 {nombre_dia} | {titulo} - GANADORES ⚽', src)


if __name__ == "__main__":
    unittest.main()
