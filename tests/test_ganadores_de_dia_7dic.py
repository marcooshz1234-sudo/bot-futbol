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


class HuecosThreads(unittest.TestCase):
    """07/12: los picks sueltos de Telegram ocupaban huecos de Threads aunque no salen allí."""
    def test_pick_suelto_no_ocupa(self):
        import threads_locas as T
        self.assertTrue(T.solo_telegram({"id": "2026-12-07-pick-extra-cadiz", "sel": ["1|Total - Away|Over 0.5"],
                                         "texto": "🍀 El Cádiz marca @1,53"}))
        self.assertFalse(T.solo_telegram({"id": "2026-12-07-loca-th-1300-x100", "sel": ["1|a|b", "2|c|d"],
                                          "texto": "🍀 a\n🍀 b"}))
