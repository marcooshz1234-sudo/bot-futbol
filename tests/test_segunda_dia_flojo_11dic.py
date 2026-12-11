"""11/12 (Marcos): los días sin competición europea y con pocos partidos de primera (viernes, algún lunes), los
partidos de Segunda española se cogen siempre. Días de grandes con 8 o más partidos o con Europa: sin Segunda."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import grandes_ligas as G  # noqa: E402


def fx(fid, liga, fecha):
    return {"fixture": {"id": fid, "date": fecha}, "league": {"id": liga}}


class SegundaDiaFlojo(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        # viernes 11/12: 4 partidos de las grandes; sábado 12/12: 9 de LaLiga; jueves 10/12: Europa League
        (self.tmp / "calendario_140.json").write_text(json.dumps(
            [fx(1, 140, "2026-12-11T20:00:00+00:00")] + [fx(10 + i, 140, f"2026-12-12T{10 + i}:00:00+00:00") for i in range(9)]))
        (self.tmp / "calendario_135.json").write_text(json.dumps([fx(2, 135, "2026-12-11T19:45:00+00:00"),
                                                                  fx(3, 135, "2026-12-10T19:45:00+00:00")]))
        (self.tmp / "calendario_3.json").write_text(json.dumps([fx(4, 3, "2026-12-10T20:00:00+00:00")]))
        (self.tmp / "calendario_141.json").write_text(json.dumps([fx(500, 141, "2026-12-11T19:30:00+00:00"),
                                                                  fx(501, 141, "2026-12-12T16:00:00+00:00"),
                                                                  fx(502, 141, "2026-12-10T19:30:00+00:00")]))
        G._CACHE.clear()

    def tearDown(self):
        G._CACHE.clear()

    def test_viernes_flojo_entra_segunda(self):
        self.assertIn(141, G.permitidas("2026-12-11", self.tmp))
        self.assertFalse(G.fuera_de_grandes({"sel": ["500|Match Winner|Home"]}, "2026-12-11", self.tmp))

    def test_sabado_de_primera_sin_segunda(self):
        self.assertNotIn(141, G.permitidas("2026-12-12", self.tmp))
        self.assertTrue(G.fuera_de_grandes({"sel": ["501|Match Winner|Home"]}, "2026-12-12", self.tmp))

    def test_dia_europeo_sin_segunda(self):
        self.assertTrue(G.fuera_de_grandes({"sel": ["502|Match Winner|Home"]}, "2026-12-10", self.tmp))

    def test_otra_liga_sigue_fuera(self):
        self.assertTrue(G.fuera_de_grandes({"sel": ["999|Match Winner|Home"]}, "2026-12-11", self.tmp))


if __name__ == "__main__":
    unittest.main()
