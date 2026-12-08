"""08/12: la combi de tiros del Napoli–Brugge llevaba «Tresoldi 3+» y «Tresoldi 4+»: un jugador, una pata."""
import unittest
from datetime import datetime
import threads_locas as T
from bot import MADRID


def pata(op, c):
    return {"familia": "jugador", "mercado": "Player Shots", "opcion": op, "cuota": c, "texto": op, "tipo": "jugador"}


class UnJugador(unittest.TestCase):
    def test_sin_repetir_jugador(self):
        pt = {"fid": 9, "local": "Napoli", "visitante": "Club Brugge KV", "liga": "UEFA Champions League",
              "ini": datetime(2026, 12, 8, 21, 0, tzinfo=MADRID),
              "patas": [pata("Nicolo Tresoldi - 3", 1.8), pata("Carlos Forbs - 2", 1.7), pata("Nicolo Tresoldi - 4", 3.1),
                        pata("Scott McTominay - 2", 1.6)]}
        from unittest import mock
        with mock.patch.object(T, "respaldado", lambda *a: True):
            r = T.tiros_partido([pt], 1, {})
        self.assertIsNotNone(r)
        texto = r[2]
        self.assertEqual(texto.count("Tresoldi"), 1)


if __name__ == "__main__":
    unittest.main()
