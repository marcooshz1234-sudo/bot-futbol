"""09/12: el vigilante avisaba de «mercado prohibido» en el pick suelto +2,5 PSV–Atlético, que sí puede salir
(picks.solo_para_pick). Ahora usa la misma regla que publicar_telegram (bot.mercado_prohibido)."""
import unittest
import bot


class VigilanteMas25(unittest.TestCase):
    def test_pick_suelto_mas25_vale(self):
        p = {"id": "2026-12-09-pick-claude-psv-mas25", "origen": "claude", "sel": ["1635706|Goals Over/Under|Over 2.5"]}
        self.assertIsNone(bot.mercado_prohibido(p))

    def test_vigilante_usa_la_misma_regla(self):
        import vigilante
        self.assertIn("mercado_prohibido(p)", open(vigilante.__file__).read())


if __name__ == "__main__":
    unittest.main()
