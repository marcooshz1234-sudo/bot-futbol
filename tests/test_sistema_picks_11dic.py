"""11/12 (Marcos, ORDEN_CLAUDE_SISTEMA_PICKS): los picks de Telegram del bot solo salen si pasan el listón
(≥78 % y ventaja ≥5; faltas/remates de jugador y +2,5 goles: ≥82 % y ventaja ≥8), sin mercados prohibidos, cuota
1,35-1,80, máximo 2 por partido y nunca dos de la misma familia. Sin relleno por volumen."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ajustes  # noqa: E402
import sistema_picks as SP  # noqa: E402


class SistemaPicks(unittest.TestCase):
    def test_liston_normal(self):
        self.assertTrue(SP.evaluar("1|Total - Home|Over 0.5", 1.40, 0.80)["ok"])          # 80 % vs 71 %
        self.assertFalse(SP.evaluar("1|Total - Home|Over 0.5", 1.40, 0.75)["ok"])         # < 78 %
        self.assertFalse(SP.evaluar("1|Total - Home|Over 0.5", 1.25, 0.84)["ok"])         # cuota < 1,35
        self.assertFalse(SP.evaluar("1|Match Winner|Home", 1.36, 0.78)["ok"])             # ventaja 4 < 5

    def test_duros(self):
        self.assertFalse(SP.evaluar("1|Player Fouls Committed|Patrizio Masini - 2", 1.67, 0.80)["ok"])   # < 82 %
        self.assertTrue(SP.evaluar("1|Player Fouls Committed|Patrizio Masini - 2", 1.67, 0.83)["ok"])
        self.assertFalse(SP.evaluar("1|Goals Over/Under|Over 2.5", 1.80, 0.60)["ok"])
        self.assertTrue(SP.evaluar("1|Goals Over/Under|Over 1.5", 1.36, 0.85)["ok"])     # +1,5 es normal

    def test_prohibidos(self):
        for s in ("1|Both Teams Score|Yes", "1|Total - Home|Under 1.5", "1|Cards Over/Under|Over 3.5",
                  "1|Goals Over/Under First Half|Over 0.5"):
            self.assertEqual(SP.evaluar(s, 1.50, 0.95)["clase"], "prohibido", s)
            self.assertFalse(SP.evaluar(s, 1.50, 0.95)["ok"], s)

    def test_correlacion(self):
        pub = ["9|Player Fouls Committed|Patrizio Masini - 2"]
        p = {"sel": ["9|Player Fouls Committed|Ilario Monterisi - 2"]}
        self.assertIn("jugador:faltas", SP.correlacion(p, pub))                             # dos faltas del mismo partido
        self.assertIsNone(SP.correlacion({"sel": ["9|Home Corners Over/Under|Over 3.5"]}, pub))
        self.assertIn("2 picks", SP.correlacion({"sel": ["9|Match Winner|Home"]}, pub + ["9|Home Corners Over/Under|Over 3.5"]))

    def test_solo_picks_auto(self):
        self.assertTrue(SP.es_pick_auto({"_auto": True, "id": "2026-12-12-pick-seguro-3"}))
        self.assertFalse(SP.es_pick_auto({"id": "2026-12-12-pick-claude-x"}))              # los de Claude los revisa él
        self.assertFalse(SP.es_pick_auto({"_auto": True, "id": "2026-12-12-escalera"}))

    def test_publicar_usa_la_orden_y_sin_relleno(self):
        src = open(Path(__file__).resolve().parent.parent / "publicar_telegram.py", encoding="utf-8").read()
        self.assertIn("SP.evaluar_post(p)", src)
        self.assertIn("SP.apuntar(p, ahora)", src)
        self.assertFalse(ajustes.AJUSTES_ROLES["minimo_diario"]["v"])


if __name__ == "__main__":
    unittest.main()
