"""07/12 (Marcos: «sí» a los matices de las paradas): 2+ o 3+, una por combi, líneas de la API coherentes."""
import unittest
from unittest import mock
import bot

CU = {"cuotas": {"Goalkeeper Saves": [["Alfonso Herrero - 1", "1.06"], ["Alfonso Herrero - 2", "1.22"],
                                      ["Alfonso Herrero - 3", "1.62"], ["Odisseas Vlachodimos - 2", "1.62"],
                                      ["Raro - 1", "1.50"], ["Raro - 2", "1.30"]]}}


def post(*sels):
    return {"id": "2026-12-07-combi-prueba", "sel": [f"1|{s}" for s in sels]}


class Paradas(unittest.TestCase):
    def setUp(self):
        self.p = mock.patch.object(bot, "leer", side_effect=lambda r, d=None: CU if "proximos" in str(r) else d)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def test_herrero_2_vale(self):
        self.assertIsNone(bot.mercado_prohibido(post("Goalkeeper Saves|Alfonso Herrero - 2", "To Win Either Half|Home")))

    def test_1_o_4_no(self):
        self.assertTrue(bot.mercado_prohibido(post("Goalkeeper Saves|Alfonso Herrero - 1")))

    def test_dos_porteros_no(self):
        self.assertTrue(bot.mercado_prohibido(post("Goalkeeper Saves|Alfonso Herrero - 2",
                                                   "Goalkeeper Saves|Odisseas Vlachodimos - 2")))

    def test_linea_desplazada_no(self):
        self.assertIn("desplazada", bot.mercado_prohibido(post("Goalkeeper Saves|Raro - 2")))

    def test_sigue_prohibido_lo_demas(self):
        self.assertTrue(bot.mercado_prohibido(post("Cards Over/Under|Over 4.5")))


if __name__ == "__main__":
    unittest.main()
