"""09/12 (Marcos): día de Champions/Europa League → solo esas en Telegram; día con 5 grandes o Conference → solo esas;
día sin nada de eso → cualquier liga (Championship, Segunda…)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import grandes_ligas as G  # noqa: E402


def fx(fid, liga, fecha):
    return {"fixture": {"id": fid, "date": fecha}, "league": {"id": liga}}


class SoloEuropa(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "calendario_2.json").write_text(json.dumps([fx(1, 2, "2026-12-09T20:00:00+00:00")]))
        (self.tmp / "calendario_140.json").write_text(json.dumps([fx(2, 140, "2026-12-09T18:00:00+00:00"),
                                                                   fx(3, 140, "2026-12-12T18:00:00+00:00")]))
        G._CACHE.clear()

    def tearDown(self):
        G._CACHE.clear()

    def test_dia_de_champions(self):
        self.assertEqual(G.permitidas("2026-12-09", self.tmp), {2, 3, 848})
        self.assertTrue(G.liga_permitida(848, "2026-12-09", self.tmp))   # 10/12: la Conference también
        self.assertTrue(G.liga_permitida(2, "2026-12-09", self.tmp))
        self.assertFalse(G.liga_permitida(140, "2026-12-09", self.tmp))   # ni LaLiga
        self.assertFalse(G.liga_permitida(40, "2026-12-09", self.tmp))    # ni Championship
        self.assertTrue(G.fuera_de_grandes({"sel": ["2|Match Winner|Home"]}, "2026-12-09", self.tmp))
        self.assertFalse(G.fuera_de_grandes({"sel": ["1|Match Winner|Home"]}, "2026-12-09", self.tmp))

    def test_dia_de_grandes(self):
        self.assertTrue(G.liga_permitida(140, "2026-12-12", self.tmp))
        self.assertTrue(G.liga_permitida(848, "2026-12-12", self.tmp))
        self.assertFalse(G.liga_permitida(40, "2026-12-12", self.tmp))

    def test_dia_flojo(self):
        self.assertIsNone(G.permitidas("2026-12-15", self.tmp))
        self.assertTrue(G.liga_permitida(40, "2026-12-15", self.tmp))
        self.assertTrue(G.liga_permitida(141, "2026-12-15", self.tmp))

    def test_picks_datos_lo_usa(self):
        import picks_datos
        self.assertIn("liga_permitida", open(picks_datos.__file__).read())


if __name__ == "__main__":
    unittest.main()
