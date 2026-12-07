"""07/12 (Marcos: «que salgan solos pero con argumentos»): copias sin sel → sus argumentos o datos de los últimos 10."""
import unittest
from datetime import datetime
from unittest import mock

import copiar_tipsters as C
import datos_copia as D
from bot import MADRID

G = lambda gf, gc: {"gf": gf, "gc": gc, "casa": True}


class Frases(unittest.TestCase):
    def test_over_con_numeros(self):
        ul = [G(2, 1)] * 7 + [G(1, 0)] * 3
        uv = [G(3, 1)] * 6 + [G(0, 0)] * 4
        f = D.frases("Goals Over/Under", "Over 2.5", "Hibernian", "Rangers", ul, uv)
        self.assertIn("Más de 2,5 goles en 7 de los últimos 10 del Hibernian.", f)
        self.assertIn("Más de 2,5 goles en 6 de los últimos 10 del Rangers.", f)
        self.assertTrue(all(any(c.isdigit() for c in x) for x in f))
        self.assertFalse(any("º" in x for x in f))   # nunca posiciones en la tabla

    def test_pocos_partidos_nada(self):
        self.assertEqual(D.frases("Goals Over/Under", "Over 2.5", "A", "B", [G(1, 1)] * 3, [G(1, 1)] * 10), [])

    def test_gana(self):
        f = D.frases("Match Winner", "Home", "A", "B", [G(2, 0)] * 8 + [G(0, 1)] * 2, [G(0, 2)] * 6 + [G(1, 1)] * 4)
        self.assertIn("El A ha ganado 8 de sus últimos 10.", f)
        self.assertIn("El B ha perdido 6 de sus últimos 10.", f)


PK = {"dia": "2026-12-07", "tipster": "TipsAnalistas", "local": "Hibernian", "visitante": "Rangers",
      "texto": "Más de 2.5 goles en el partido", "mercado": "Goals Over/Under", "opcion": "Over 2.5",
      "partido_id": None, "cuota": 1.61, "hora": "21:00"}
AHORA = datetime(2026, 12, 7, 18, 0, tzinfo=MADRID)
INI = datetime(2026, 12, 7, 21, 0, tzinfo=MADRID)


class Copia(unittest.TestCase):
    def test_sin_argumentos_saca_datos_y_sale_sola(self):
        with mock.patch.object(D, "lineas", return_value=["Más de 2,5 goles en 7 de los últimos 10 del Hibernian."]):
            p = C.post_suelto(dict(PK), INI, AHORA, 1)
        self.assertIn("7 de los últimos 10", p["texto"])
        self.assertTrue(p.get("sin_seguimiento"))
        self.assertFalse(p.get("requiere_ok"))

    def test_con_sus_argumentos_se_quedan(self):
        pk = dict(PK, argumento_propio=True, argumento=["El Rangers llega lanzado, con cinco victorias seguidas"])
        with mock.patch.object(D, "lineas", side_effect=AssertionError("no hace falta")):
            p = C.post_suelto(pk, INI, AHORA, 1)
        self.assertIn("cinco victorias seguidas", p["texto"])
        self.assertTrue(p.get("sin_seguimiento"))

    def test_sin_nada_espera_ok(self):
        with mock.patch.object(D, "lineas", return_value=[]):
            p = C.post_suelto(dict(PK), INI, AHORA, 1)
        self.assertTrue(p.get("requiere_ok"))
        self.assertFalse(p.get("sin_seguimiento"))


if __name__ == "__main__":
    unittest.main()
