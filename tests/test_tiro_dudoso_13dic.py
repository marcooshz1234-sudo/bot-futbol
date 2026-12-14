import unittest
import picks, avisos

def partido(tiros_eq, tiros_j):
    j = {"id": 1, "nombre": "J. Quansah", "min": 84, "tiros": tiros_j}
    otro = {"id": 2, "nombre": "A. Otro", "min": 90, "tiros": 3}
    return {"id": 999, "estado": "FT", "local": {"id": 10}, "visitante": {"id": 20},
            "jugadores": {"20": [j, otro]}, "stats": {"20": {"tiros": tiros_eq}}}

PK = {"mercado": "Away Player Shots", "opcion": "Jarell Quansah - 1", "tipo": "jugador"}

class TiroDudoso(unittest.TestCase):
    def setUp(self):
        picks._CORRECCIONES = []

    def tearDown(self):
        picks._CORRECCIONES = None

    def test_tiros_sin_dueno_no_da_rojo(self):   # 13/12: Quansah, tiro bloqueado que la fuente no apuntó
        self.assertIsNone(picks.evaluar_pick(PK, partido(tiros_eq=5, tiros_j=0)))

    def test_sin_tiros_sin_dueno_es_rojo(self):
        self.assertFalse(picks.evaluar_pick(PK, partido(tiros_eq=3, tiros_j=0)))

    def test_lejos_de_la_linea_es_rojo(self):
        pk = dict(PK, opcion="Jarell Quansah - 3")
        self.assertFalse(picks.evaluar_pick(pk, partido(tiros_eq=9, tiros_j=1)))

    def test_correccion_manda(self):
        picks._CORRECCIONES = [{"partido": 999, "jugador": "Jarell Quansah", "campo": "tiros", "valor": 0}]
        self.assertFalse(picks.evaluar_pick(PK, partido(tiros_eq=5, tiros_j=0)))
        picks._CORRECCIONES = [{"partido": 999, "jugador": "Jarell Quansah", "campo": "tiros", "valor": 1}]
        self.assertTrue(picks.evaluar_pick(PK, partido(tiros_eq=5, tiros_j=0)))

    def test_aviso(self):
        pub = [{"id": "x-pick-claude-q", "picks": [{"texto": "Jarell Quansah: 1+ tiros", "estado": "pendiente",
                                                    "estado_partido": "FT", "partido": "Werder – Leverkusen"}]}]
        out = avisos.tiros_dudosos(pub)
        self.assertEqual(len(out), 1)
        self.assertIn("REVISA ESTE TIRO", out[0][1])
        pub[0]["picks"][0]["estado"] = "verde"
        self.assertEqual(avisos.tiros_dudosos(pub), [])

if __name__ == "__main__":
    unittest.main()


class JugadorUnoAlDia(unittest.TestCase):
    def test_un_jugador_al_dia(self):
        import sistema_picks as SP
        def P(i, sel, c=1.6):
            return {"id": i, "sel": [sel], "cuotas": [c], "prob_estimada": 0.9, "_auto": True, "fecha": "2026-12-14T12:00"}
        posts = [P("a", "1|Player Fouls Committed|Uno - 1"), P("b", "2|Home Player Shots|Dos - 1"),
                 P("c", "3|Total - Home|Over 0.5")]
        plan = SP.plan_dia("2026-12-14", posts)
        jug = [k for k in ("a", "b") if plan[k][0] in ("sale", "menor")]
        self.assertEqual(len(jug), 1)
        self.assertEqual(plan["c"][0], "sale")


class SinHistorial(unittest.TestCase):
    def test_plantilla_sin_historial(self):
        src = open("plantillas.py", encoding="utf-8").read()
        self.assertNotIn("📊 Historial:", src)


class PatasDoble(unittest.TestCase):
    def test_cuota_total_no_es_pata(self):   # 13/12: la doble caducó sin foto por esta línea
        import tarjeta_tg as T
        tx = ("Doble del día 🍀\n\n🇩🇪 Mainz – Friburgo · 15:30 → Gol en la 1.ª parte @1,33\n"
              "🇫🇷 Rennes – Mónaco · 17:15 → Gol en la 1.ª parte @1,28\n\n🍀 Cuota total @1,70")
        self.assertEqual(T.patas(tx), ["Gol en la 1.ª parte", "Gol en la 1.ª parte"])


class EscaleraMas25(unittest.TestCase):
    def test_escalera_mas_25_no_es_combi(self):   # 14/12: la escalera de Juventus–Monza no salió por la regla de combis
        import bot
        self.assertIsNone(bot.mercado_prohibido({"id": "2026-12-14-escalera", "sel": ["1|Goals Over/Under|Over 2.5"]}))
        self.assertIsNotNone(bot.mercado_prohibido({"id": "2026-12-14-escalera", "sel": ["1|Goals Over/Under|Under 2.5"]}))


class BorradoNoBloquea(unittest.TestCase):
    def test_codigo(self):   # 14/12: un post borrado no impide volver a subir el mismo pick
        src = open("combis_dia.py", encoding="utf-8").read()
        self.assertIn('if p["id"] in fuera:', src)
