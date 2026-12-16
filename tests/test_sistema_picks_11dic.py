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
        self.assertFalse(SP.evaluar("1|Total - Home|Over 0.5", 1.40, 0.74)["ok"])         # < 75 % (11/12: antes 78)
        self.assertFalse(SP.evaluar("1|Total - Home|Over 0.5", 1.25, 0.84)["ok"])         # cuota < 1,35
        self.assertFalse(SP.evaluar("1|Match Winner|Home", 1.36, 0.78)["ok"])             # ventaja 4 < 5

    def test_duros(self):
        self.assertFalse(SP.evaluar("1|Player Fouls Committed|Patrizio Masini - 2", 1.67, 0.76)["ok"])   # < 78 %
        self.assertTrue(SP.evaluar("1|Player Fouls Committed|Patrizio Masini - 2", 1.67, 0.86)["ok"])   # 13/12: jugador ≥ 85 %
        self.assertFalse(SP.evaluar("1|Player Fouls Committed|Patrizio Masini - 2", 1.67, 0.83)["ok"])
        self.assertFalse(SP.evaluar("1|Goals Over/Under|Over 2.5", 1.80, 0.60)["ok"])
        self.assertTrue(SP.evaluar("1|Goals Over/Under|Over 1.5", 1.45, 0.85)["ok"])     # +1,5 es normal (15/12: desde 1,40)

    def test_prohibidos(self):
        for s in ("1|Both Teams Score|No", "1|Total - Home|Under 1.5", "1|Cards Over/Under|Over 3.5",
                  "1|Goals Over/Under First Half|Under 1.5"):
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
        self.assertIn("SP.plan_dia(", src)
        self.assertIn("SP.apuntar(p, ahora)", src)
        self.assertFalse(ajustes.AJUSTES_ROLES["minimo_diario"]["v"])


if __name__ == "__main__":
    unittest.main()


class MinimoDiario(unittest.TestCase):
    """11/12 13:20 (Marcos): mínimo 3 picks entre semana y 5 el finde; se completa con «menor confianza»."""

    def post(self, i, sel, cuota, prob):
        return {"id": f"2026-12-14-pick-seguro-{i}", "_auto": True, "sel": [sel], "cuotas": [cuota], "prob_estimada": prob}

    def test_minimos(self):
        self.assertEqual(SP.minimo_dia("2026-12-14"), 4)   # lunes
        self.assertEqual(SP.minimo_dia("2026-12-12"), 4)   # sábado
        self.assertEqual(SP.minimo_dia("2026-12-13"), 4)   # domingo

    def test_completa_hasta_el_minimo(self):
        posts = [self.post(1, "1|Total - Home|Over 0.5", 1.40, 0.82),      # pasa
                 self.post(2, "2|Match Winner|Home", 1.60, 0.70),           # no pasa → menor confianza
                 self.post(3, "3|Total - Away|Over 0.5", 1.45, 0.72),       # no pasa → menor confianza
                 self.post(4, "4|Double Chance|Home/Draw", 1.40, 0.68),     # sobra (ya hay 3)
                 self.post(5, "5|Both Teams Score|Yes", 1.50, 0.90)]        # prohibido, nunca
        plan = SP.plan_dia("2026-12-14", posts)
        self.assertEqual(plan["2026-12-14-pick-seguro-1"][0], "sale")
        self.assertEqual(plan["2026-12-14-pick-seguro-3"][0], "no")      # 21:42: ya hay 2 de goles
        # 16/12 tarde (Marcos: «no se rellena con picks flojos»): los que no pasan, no salen
        self.assertEqual(plan["2026-12-14-pick-seguro-2"][0], "no")
        self.assertEqual(plan["2026-12-14-pick-seguro-4"][0], "no")
        self.assertEqual(plan["2026-12-14-pick-seguro-5"][0], "sale")    # 21:42: ambos marcan sí vuelve

    def test_los_manuales_cuentan(self):
        posts = [self.post(2, "2|Match Winner|Home", 1.60, 0.70)]
        self.assertEqual(SP.plan_dia("2026-12-14", posts, n_manuales=4)["2026-12-14-pick-seguro-2"][0], "no")

    def test_etiqueta(self):
        # 14/12 (Marcos: «tenemos que ser un canal de confianza»): sin etiqueta, solo stake 2/10
        self.assertNotIn("menor confianza", SP.con_etiqueta("Pick\n🧠 Stake 3/10"))
        self.assertIn("Stake 2/10", SP.con_etiqueta("Pick\n🧠 Stake 3/10"))
        src = open(Path(__file__).resolve().parent.parent / "publicar_telegram.py", encoding="utf-8").read()
        self.assertIn("SP.plan_dia(", src)
        self.assertNotIn("SP.con_etiqueta(texto)", src)   # 16/12 tarde: ya no hay relleno
        self.assertIn("V.quitar_etiquetas(texto)", src)


class Muestra(unittest.TestCase):
    """11/12: con menos de 10 partidos −5 puntos y con menos de 8 −10 (un 7/7 ya no pasa solo); un jugador, una cosa."""

    def test_penaliza_muestra(self):
        self.assertAlmostEqual(SP.prob_bot({"fuerza": 0.85, "detalle": "Dayot Upamecano 7/7"}), 0.85)
        self.assertAlmostEqual(SP.prob_bot({"fuerza": 0.86, "detalle": "Jarell Quansah 8/8"}), 0.86)
        self.assertAlmostEqual(SP.prob_bot({"fuerza": 0.80, "detalle": "A 9/10 · B 8/10"}), 0.80)

    def test_mismo_jugador(self):
        pub = ["7|Away Player Shots|Dayot Upamecano - 1"]
        self.assertIn("Upamecano", SP.correlacion({"sel": ["7|Player Fouls Committed|Dayot Upamecano - 1"]}, pub))


class Dobles(unittest.TestCase):
    """11/12 13:24 (Marcos): los buenos de menos de 1,40 se juntan de dos en dos; solo, no sale."""

    def p(self, i, fid, cuota, prob, hora):
        return {"id": f"2026-12-14-pick-seguro-{i}", "_auto": True, "sel": [f"{fid}|Total - Home|Over 0.5"],
                "cuotas": [cuota], "prob_estimada": prob, "fecha": f"2026-12-14T{hora}",
                "texto": f"Vamos 🍀\n\n🇪🇸 Equipo{i} – Rival · 21:00\n\n🍀 Equipo{i} marca @{cuota}\n🧠 Stake 4/10"}

    def test_junta_dos_buenos(self):
        posts = [self.p(1, 10, 1.36, 0.85, "12:00"), self.p(2, 20, 1.38, 0.84, "13:00"), self.p(3, 30, 1.60, 0.80, "14:00")]
        plan = SP.plan_dia("2026-12-14", posts)
        # 15/12 (Marcos): ya no hay dobles; lo de menos de 1,40 no sale
        self.assertEqual(plan["2026-12-14-pick-seguro-1"][0], "no")
        self.assertEqual(plan["2026-12-14-pick-seguro-2"][0], "no")
        self.assertEqual(plan["2026-12-14-pick-seguro-3"][0], "sale")
        t = SP.texto_doble(posts[0], posts[1])
        self.assertIn("Equipo1 marca", t)
        self.assertIn("Equipo2 marca", t)
        self.assertIn("@1,88", t)
        self.assertNotIn("Stake 4/10", t)

    def test_solo_no_sale_y_malo_no_se_junta(self):
        posts = [self.p(1, 10, 1.36, 0.85, "12:00"), self.p(2, 20, 1.38, 0.60, "13:00")]   # el 2 no es bueno
        plan = SP.plan_dia("2026-12-14", posts)
        self.assertEqual(plan["2026-12-14-pick-seguro-1"][0], "no")
        self.assertNotEqual(plan["2026-12-14-pick-seguro-2"][0], "menor")   # tampoco de relleno (menos de 1,40)

    def test_mismo_partido_no(self):
        posts = [self.p(1, 10, 1.36, 0.85, "12:00"), self.p(2, 10, 1.38, 0.84, "13:00")]
        plan = SP.plan_dia("2026-12-14", posts)
        self.assertNotEqual(plan["2026-12-14-pick-seguro-1"][0], "doble")
