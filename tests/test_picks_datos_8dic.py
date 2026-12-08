"""08/12 (Marcos: «enseña al bot a hacerlo como nosotros»): picks por los últimos 10 de los dos equipos."""
import unittest
from datetime import datetime, timedelta
from unittest import mock
import picks_datos as PD
import combis_dia as C
from bot import MADRID


def fila(gf, gc, hf=0, hc=0, c=4, cr=4):
    return {"gf": gf, "gc": gc, "hf": hf, "hc": hc, "c": c, "cr": cr, "t": 10, "tr": 10}


class Reglas(unittest.TestCase):
    def test_marca_visitante_mira_al_rival(self):
        fl, fv, txt, lado = PD.reglas("Total - Away", "Over 0.5", "Roma", "Sporting")
        self.assertEqual((txt, lado), ("Sporting marca", "visitante"))
        roma = [fila(1, 1)] * 7 + [fila(2, 0)] * 3          # encaja en 7/10
        sporting = [fila(2, 1)] * 9 + [fila(0, 0)]            # marca en 9/10
        self.assertEqual(PD.cuenta(sporting, fv), (9, 10))
        self.assertEqual(PD.cuenta(roma, fl), (7, 10))

    def test_gana_visitante(self):
        fl, fv, txt, lado = PD.reglas("Match Winner", "Away", "Aston Villa", "PSG")
        self.assertEqual(txt, "Gana el PSG")
        self.assertEqual(PD.cuenta([fila(0, 1)] * 8 + [fila(2, 0)] * 2, fl), (8, 10))   # el Villa pierde 8/10

    def test_encoge_jugadores_mas(self):
        self.assertLess(PD.encoge(7, 7, "jugador"), PD.encoge(9, 10, "equipo"))


class Integracion(unittest.TestCase):
    def test_un_partido_un_pick_y_maximo_dos_jugadores(self):
        hora = datetime(2026, 12, 9, 12, 30, tzinfo=MADRID)
        f = (hora + timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M")
        cands = [{"partido_id": 1, "mercado": "Player Shots", "opcion": "A - 1", "cuota": 1.5, "fecha": f, "tipo": "jugador", "fuerza": 0.9, "liga_id": 2},
                 {"partido_id": 2, "mercado": "Total - Away", "opcion": "Over 0.5", "cuota": 1.44, "fecha": f, "tipo": "equipo", "fuerza": 0.8, "liga_id": 2}]
        hechos = [{"partido_id": 8, "tipo": "jugador", "mercado": "Player Shots", "opcion": "x - 1"},
                  {"partido_id": 9, "tipo": "jugador", "mercado": "Player Fouls Committed", "opcion": "y - 1"}]
        with mock.patch.object(PD, "candidatos", lambda *a: cands):
            p = C.pick_por_datos("2026-12-09", hora, {2}, set(), (), hechos)
            self.assertIsNone(p)                                   # el 2 ya tiene pick y ya hay 2 de jugador
            p = C.pick_por_datos("2026-12-09", hora, set(), set(), (), hechos)
            self.assertEqual(p["partido_id"], 2)

    def test_favorito_sin_menos_goles(self):
        ex = {"partido": {"fixture": {"id": 5, "date": "2026-12-10T20:00:00+00:00"}, "league": {"id": 848, "name": "Conference"},
                          "teams": {"home": {"id": 1, "name": "Midtjylland"}, "away": {"id": 2, "name": "Lincoln"}}},
              "cuotas": {"Match Winner": [["Home", "1.15"], ["Away", "15"]], "Total - Home": [["Under 2.5", "1.73"]]}}
        hist = {1: [{"goles": [1, 0], "local": {"id": 1}, "visitante": {"id": 3}, "stats": {}}] * 10,
                2: [{"goles": [0, 1], "local": {"id": 4}, "visitante": {"id": 2}, "stats": {}}] * 10}
        self.assertEqual(PD.de_partido(ex, hist, 1.35, 2.10), [])


if __name__ == "__main__":
    unittest.main()
