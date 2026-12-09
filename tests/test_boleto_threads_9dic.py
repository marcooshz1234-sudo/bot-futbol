"""09/12: el boleto de Marcos (Betis–Como +9,5 tiros a puerta, una pata) no salía en Threads porque pick_suelto lo
mandaba solo a Telegram. Los boletos de Marcos van a Threads con su captura (regla del 16/11)."""
import unittest
import redes


class BoletoThreads(unittest.TestCase):
    def test_boleto_una_pata_no_es_pick_suelto(self):
        p = {"id": "2026-12-09-boleto-betis-tiros-th", "sel": ["1635637|Total ShotOnGoal|Over 9.5"], "solo_en": ["threads"]}
        self.assertFalse(redes.pick_suelto(p))

    def test_pick_suelto_normal_sigue_igual(self):
        p = {"id": "2026-12-09-pick-claude-x", "sel": ["1|Both Teams Score|Yes"]}
        self.assertTrue(redes.pick_suelto(p))


if __name__ == "__main__":
    unittest.main()
