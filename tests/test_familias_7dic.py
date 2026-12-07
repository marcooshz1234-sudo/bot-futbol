"""07/12 (Marcos: «arregla el bot para que haga los mejores picks»): fuera de Telegram las familias que aciertan menos
de lo que dice su cuota en el registro del bot."""
import unittest
from unittest import mock
import familias as F
import combis_dia as C

T = {"jugador:faltas": {"n": 99, "ventaja": -0.115}, "Goals Over/Under|Over": {"n": 40, "ventaja": 0.032},
     "Double Chance": {"n": 10, "ventaja": -0.2}}


class Familias(unittest.TestCase):
    def test_familia(self):
        self.assertEqual(F.familia({"mercado": "Player Fouls Committed", "opcion": "X - 1"}), "jugador:faltas")
        self.assertEqual(F.familia({"mercado": "Goals Over/Under", "opcion": "Over 2.5"}), "Goals Over/Under|Over")
        self.assertEqual(F.familia({"mercado": "Away Player Shots", "opcion": "X - 1"}), "jugador:tiros")

    def test_apta(self):
        self.assertFalse(F.apta({"mercado": "Player Fouls Committed", "opcion": "X - 1"}, T))
        self.assertTrue(F.apta({"mercado": "Goals Over/Under", "opcion": "Over 2.5"}, T))
        self.assertTrue(F.apta({"mercado": "Double Chance", "opcion": "Home/Draw"}, T))   # pocos casos: no se juzga

    def test_las_faltas_no_van_sueltas(self):
        with mock.patch.object(F, "tabla", lambda: T):
            self.assertTrue(C.mercado_flojo_tg({"mercado": "Player Fouls Committed", "opcion": "Logan Costa - 1"}))
            self.assertFalse(C.mercado_flojo_tg({"mercado": "Goals Over/Under", "opcion": "Over 2.5"}))


if __name__ == "__main__":
    unittest.main()
