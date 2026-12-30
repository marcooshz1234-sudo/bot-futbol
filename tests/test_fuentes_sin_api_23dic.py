import json
import unittest
from pathlib import Path

import cuotas_oddspapi as C
import fuente_espn as E

DEFS = json.loads((Path(C.__file__).parent / "datos" / "oddspapi_mercados.json").read_text(encoding="utf-8"))


def o(precio):
    return {"players": {"0": {"price": precio, "active": True}}}


class CuotasOddsPapi(unittest.TestCase):
    def test_nombres_de_api_football(self):
        b365 = {"markets": {
            "101": {"outcomes": {"101": o(1.5), "102": o(4.0), "103": o(6.0)}},
            "104": {"outcomes": {"104": o(1.8), "105": o(1.9)}},
            "1010": {"outcomes": {"1010": o(1.7), "1011": o(2.1)}},
            "101902": {"outcomes": {"101902": o(1.1), "101903": o(1.2), "101904": o(2.5)}},
            "101420": {"outcomes": {"101420": o(1.62), "101421": o(2.2)}},
            "10308": {"outcomes": {"10308": o(3.0), "10309": o(1.3)}},
        }}
        c = C.convertir(b365, DEFS)
        self.assertEqual(dict(c["Match Winner"]), {"Home": "1.50", "Draw": "4.00", "Away": "6.00"})
        self.assertEqual(dict(c["Both Teams Score"]), {"Yes": "1.80", "No": "1.90"})
        self.assertEqual(dict(c["Goals Over/Under"]), {"Over 2.5": "1.70", "Under 2.5": "2.10"})
        self.assertEqual(dict(c["Double Chance"]), {"Home/Draw": "1.10", "Home/Away": "1.20", "Draw/Away": "2.50"})
        self.assertEqual(dict(c["Home Corners Over/Under"]), {"Over 2.5": "1.62", "Under 2.5": "2.20"})
        self.assertEqual(dict(c["Win Both Halves"]), {"Home": "3.00"})

    def test_sin_lineas_asiaticas(self):
        asi = [k for k, d in DEFS.items() if d[0] == "Over Under Full Time" and d[1] == 2.25]
        if asi:
            k = asi[0]
            oid = next(iter(DEFS[k][2]))
            self.assertEqual(C.convertir({"markets": {k: {"outcomes": {oid: o(1.9)}}}}, DEFS), {})


    def test_partidos_por_torneo(self):
        src = (Path(C.__file__)).read_text(encoding="utf-8")
        self.assertIn("tournamentId=inverso[lg]", src)


class Espn(unittest.TestCase):
    def test_parecido_de_nombres(self):
        self.assertGreaterEqual(E.parecido("Brighton", "Brighton & Hove Albion"), 0.6)
        self.assertGreaterEqual(E.parecido("Manchester City", "Manchester City"), 0.6)
        self.assertLess(E.parecido("Manchester City", "Manchester United"), 0.6)
        self.assertGreaterEqual(E.parecido("Tottenham", "Tottenham Hotspur"), 0.6)

    def test_convertir_resultado(self):
        f = {"fixture": {"id": 7, "date": "2026-12-20T14:00:00+00:00", "status": {"short": "NS"}},
             "league": {"id": 39}, "teams": {"home": {"id": 51, "name": "Brighton"}, "away": {"id": 57, "name": "Ipswich"}}}
        ev = {"id": "1", "competitions": [{"status": {"type": {"name": "STATUS_FULL_TIME"}},
                                           "competitors": [{"homeAway": "home", "score": "4", "team": {"id": "a"}},
                                                           {"homeAway": "away", "score": "0", "team": {"id": "b"}}]}]}
        resumen = {"header": {"competitions": [{"competitors": [
            {"homeAway": "home", "team": {"id": "a"}, "linescores": [{"displayValue": "1"}, {"displayValue": "3"}]},
            {"homeAway": "away", "team": {"id": "b"}, "linescores": [{"displayValue": "0"}, {"displayValue": "0"}]}]}]},
            "boxscore": {"teams": [{"team": {"id": "a"}, "homeAway": "home", "statistics": [{"name": "wonCorners", "displayValue": "12"}]},
                                   {"team": {"id": "b"}, "homeAway": "away", "statistics": [{"name": "wonCorners", "displayValue": "1"}]}]},
            "keyEvents": [{"type": {"text": "Goal"}, "clock": {"displayValue": "36'"}, "team": {"id": "a"},
                           "participants": [{"athlete": {"displayName": "Diego Gómez"}}]}]}
        orig = E.bajar
        E.bajar = lambda url: resumen
        try:
            r = E.ApiEspn().convertir(f, ev)
        finally:
            E.bajar = orig
        from bot import recortar_partido
        p = recortar_partido(r)
        self.assertEqual((p["estado"], p["goles"], p["descanso"], p["goles_90"]), ("FT", [4, 0], [1, 0], [4, 0]))
        self.assertEqual(p["stats"]["51"]["corners"], 12)
        self.assertEqual(p["eventos"][0]["equipo"], 51)

    def test_directo_usa_espn_sin_plan(self):
        src = (Path(E.__file__).parent / "directo.py").read_text(encoding="utf-8")
        self.assertIn("fuente_espn.ApiEspn() if espn else API(clave)", src)


if __name__ == "__main__":
    unittest.main()
