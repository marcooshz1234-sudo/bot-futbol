"""08/12: la combi de tiros Upamecano + Molina solo sale si los dos son titulares."""
import unittest
from datetime import datetime
from unittest import mock
import alineacion_tg as A
from bot import MADRID

P = {"id": "2026-12-08-combi-tiros-champions",
     "sel": ["1|Home Player Shots|Dayot Upamecano - 1", "2|Home Player Shots|Nahuel Molina - 1"]}
INI = datetime(2026, 12, 8, 21, 0, tzinfo=MADRID)
AHORA = datetime(2026, 12, 8, 20, 5, tzinfo=MADRID)


class Combi(unittest.TestCase):
    def _con(self, tit):
        with mock.patch.object(A, "inicio", lambda fid: INI), mock.patch.object(A, "titulares", lambda fid, a, api=None: tit[fid]):
            return A.estado(P, AHORA)

    def test_es_de_jugador(self):
        self.assertTrue(A.es_de_jugador(P))
        self.assertFalse(A.es_de_jugador({"sel": ["1|Match Winner|Away"]}))

    def test_los_dos_titulares(self):
        self.assertEqual(self._con({1: ["Dayot Upamecano"] + ["x"] * 21, 2: ["Nahuel Molina"] + ["y"] * 21}), ("sale", None))

    def test_uno_no(self):
        self.assertEqual(self._con({1: ["Dayot Upamecano"] + ["x"] * 21, 2: ["y"] * 22})[0], "no")

    def test_falta_una_alineacion(self):
        self.assertEqual(self._con({1: ["Dayot Upamecano"] + ["x"] * 21, 2: None})[0], "espera")


if __name__ == "__main__":
    unittest.main()


class Confirmados(unittest.TestCase):
    def test_titulares_confirmados_a_mano(self):
        self.assertEqual(A.estado(dict(P, titulares_confirmados=True), AHORA), ("sale", None))
