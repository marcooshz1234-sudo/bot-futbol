"""13/12 (Marcos: «arréglalo»): la doble «gol en la 1.ª parte» (Mainz–Friburgo + Rennes–Mónaco) no salía: comprobar_post
seguía con la regla vieja que prohibía la 1.ª parte, aunque el reajuste del 11/12 21:42 la recupera (+0,5)."""
import unittest

import bot
import picks


class DobleGolPrimeraParte(unittest.TestCase):
    def test_gol_1t_vale_en_pick(self):
        self.assertTrue(picks.solo_para_pick("Goals Over/Under First Half", "Over 0.5"))
        self.assertFalse(picks.solo_para_pick("Goals Over/Under First Half", "Over 1.5"))

    def test_doble_cuenta_como_pick(self):
        p = {"id": "2026-12-13-pick-claude-doble-gol1t", "origen": "claude",
             "sel": ["1|Goals Over/Under First Half|Over 0.5", "2|Goals Over/Under First Half|Over 0.5"]}
        self.assertIsNone(bot.mercado_prohibido(p))

    def test_under_sigue_fuera(self):
        p = {"id": "2026-12-13-pick-claude-doble-x", "origen": "claude",
             "sel": ["1|Goals Over/Under|Under 2.5", "2|Goals Over/Under First Half|Over 0.5"]}
        self.assertTrue(bot.mercado_prohibido(p))

    def test_combi_normal_igual(self):
        p = {"id": "2026-12-13-combi-x", "sel": ["1|Goals Over/Under First Half|Over 0.5"]}
        self.assertTrue(bot.mercado_prohibido(p))


if __name__ == "__main__":
    unittest.main()
