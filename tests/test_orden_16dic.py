"""16/12 (ORDEN COMPLETA Y DEFINITIVA de Marcos): protocolo de la mañana, selector como Claude, registro y calibración,
notificaciones separadas."""
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from bot import MADRID


def t(h, dia="2026-12-17"):
    return datetime.fromisoformat(f"{dia}T{h}").replace(tzinfo=MADRID)


class Destinos(unittest.TestCase):
    def test_tipo(self):
        import destinos as D
        self.assertEqual(D.tipo_de("fallo-2026-12-16-x-threads", ""), D.TECNICO)
        self.assertEqual(D.tipo_de("api-plan-2026-12-16", ""), D.TECNICO)
        self.assertEqual(D.tipo_de("", "🚨 El bucle de publicación no da señales"), D.TECNICO)
        self.assertEqual(D.tipo_de("", "🛠️ Vigilante: he visto esto"), D.TECNICO)
        self.assertEqual(D.tipo_de("tabla-manana-2026-12-16", "☀️ TABLA"), D.OPERACIONES)
        self.assertEqual(D.tipo_de("sin-escalera-2026-12-16", "🪜⚠️ HOY NO HAY ESCALERA"), D.OPERACIONES)
        self.assertEqual(D.tipo_de("calibracion-2026-12-16T12:00", "📊"), D.OPERACIONES)

    def test_destino_con_y_sin_grupo(self):
        import destinos as D
        with mock.patch.dict("os.environ", {}, clear=False):
            self.assertEqual(D.destino(D.TECNICO, 111, control={}), (111, D.ETIQUETA[D.TECNICO]))
            self.assertEqual(D.destino(D.TECNICO, 111, control={"chats": {"tecnico": -100222}}), (-100222, ""))
            self.assertEqual(D.destino(D.OPERACIONES, 111, control={"chats": {"tecnico": -100222}}),
                             (111, D.ETIQUETA[D.OPERACIONES]))

    def test_nunca_al_canal(self):
        import destinos as D
        with mock.patch.object(D, "destino", return_value=("-100canal", "")), mock.patch("publicar_telegram.api") as api:
            with self.assertRaises(ValueError):
                D.enviar("tk", "-100canal", D.OPERACIONES, "hola", duenio=1)
            api.assert_not_called()

    def test_enviar_lleva_etiqueta(self):
        import destinos as D
        with mock.patch.object(D, "_control", return_value={}), mock.patch("publicar_telegram.api") as api:
            D.enviar("tk", "-100canal", D.TECNICO, "⚠️ Fallo", duenio=7)
            args = api.call_args[0]
            self.assertEqual(args[2]["chat_id"], 7)
            self.assertTrue(args[2]["text"].startswith(D.ETIQUETA[D.TECNICO]))


class OkAutomatico(unittest.TestCase):
    def test_escalera_ya_no_sale_sola(self):
        # 16/12 tarde (Marcos: «la escalera no sale sola: ni la tuya de las 10:30 si no contesto»)
        import publicar_telegram as PT
        p = {"id": "2026-12-17-escalera", "fecha": "2026-12-17T11:00", "requiere_ok": True, "ok_auto": "10:30"}
        self.assertIsNone(PT.ok_automatico(p, t("10:29")))
        self.assertIsNone(PT.ok_automatico(p, t("10:31")))
        self.assertIsNone(PT.ok_automatico({"fecha": "2026-12-17T11:00", "requiere_ok": True}, t("12:00")))


class TablaManana(unittest.TestCase):
    def test_una_sola_y_en_su_hora(self):
        import tabla_manana as TM
        with tempfile.TemporaryDirectory() as d, mock.patch.object(TM, "CARPETA", Path(d)), \
                mock.patch.object(TM, "generar_bot", return_value="TABLA DEL BOT"):
            self.assertIsNone(TM.que_mandar(t("09:59")))
            self.assertIsNone(TM.que_mandar(t("10:05")))                      # aún esperando la de Claude
            self.assertEqual(TM.que_mandar(t("10:16"))[1], "TABLA DEL BOT")   # Claude no la dejó
            self.assertIsNone(TM.que_mandar(t("10:16"), enviada=True))        # una sola
            self.assertIsNone(TM.que_mandar(t("10:40")))
            texto = "x\n" + TM.CABECERA + "\n" + TM.SEPARADOR + "\n\n" + TM.FRASE_FINAL
            (Path(d) / "2026-12-17.md").write_text(texto, encoding="utf-8")
            k, v = TM.que_mandar(t("10:01"))
            self.assertEqual(k, "tabla-manana-2026-12-17")
            self.assertTrue(TM.valida(v))

    def test_formato(self):
        import tabla_manana as TM
        self.assertEqual(TM.CABECERA, "| # | Pick | Partido · Hora | Cuota bet365 | Datos clave | % estimado | Riesgo | Tipo |")
        self.assertEqual(TM.FRASE_FINAL, "Dime cuáles subo y a qué hora. No subo nada hasta que me digas.")


class ProponerEscalera(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.cola, self.est = Path(self.d.name) / "cola.json", Path(self.d.name) / "escalera.json"
        self.cola.write_text("[]", encoding="utf-8")
        self.est.write_text(json.dumps({"escalon": 2, "stake": 28.0, "historial": [], "actual": None}), encoding="utf-8")

    def tearDown(self):
        self.d.cleanup()

    def test_mete_en_cola_con_ok_y_salida_1030(self):
        import proponer_escalera as PE
        with mock.patch.object(PE, "COLA", self.cola), mock.patch.object(PE, "ESTADO", self.est):
            p = PE.proponer("2026-12-17", 999, "Goals Over/Under", "Over 2.5", 1.95, "Más de 2,5 goles", "datos", "21:00")
        self.assertEqual(p["id"], "2026-12-17-escalera")
        self.assertTrue(p["requiere_ok"])
        self.assertNotIn("ok_auto", p)   # 16/12 tarde: nunca sale sola
        self.assertIn("28,00€ → 54,60€", p["texto"])
        est = json.loads(self.est.read_text(encoding="utf-8"))
        self.assertTrue(est["actual"]["manual"])
        self.assertEqual(json.loads(self.cola.read_text(encoding="utf-8"))[0]["id"], "2026-12-17-escalera")

    def test_cuota_fuera_de_180_220(self):
        import proponer_escalera as PE
        with mock.patch.object(PE, "COLA", self.cola), mock.patch.object(PE, "ESTADO", self.est):
            with self.assertRaises(ValueError):
                PE.proponer("2026-12-17", 999, "Goals Over/Under", "Over 1.5", 1.40, "x", "y", "21:00")

    def test_no_pisa_la_de_ayer_sin_cerrar(self):
        import proponer_escalera as PE
        self.est.write_text(json.dumps({"escalon": 1, "stake": 20, "historial": [],
                                        "actual": {"dia": "2026-12-16", "escalon": 1, "stake": 20}}), encoding="utf-8")
        with mock.patch.object(PE, "COLA", self.cola), mock.patch.object(PE, "ESTADO", self.est):
            with self.assertRaises(ValueError):
                PE.proponer("2026-12-17", 999, "Goals Over/Under", "Over 2.5", 1.95, "x", "y", "21:00")


class RegistroPicks(unittest.TestCase):
    def test_campos_de_la_orden(self):
        import registro_picks as R
        post = {"id": "2026-12-17-pick-claude-x", "fecha": "2026-12-17T19:00", "sel": ["1|Total - Home|Over 0.5"],
                "cuotas": [1.5], "prob_estimada": 0.8, "origen": "claude", "mensaje_id": 900}
        with mock.patch.object(R, "_posts", return_value=[post]), mock.patch.object(R, "linea_feed", return_value=(1.53, None)), \
                mock.patch.object(R, "resultado_sel", return_value="verde"), \
                mock.patch.object(R, "partido", return_value=("A – B", {"id": 140, "name": "LaLiga"})):
            r = R.construir(previo={})[post["id"]]
        for c in R.CAMPOS:
            self.assertIn(c, r)
        self.assertTrue(r["publicado"])
        self.assertEqual(r["resultado"], "verde")
        self.assertTrue(r["cuota_correcta"])
        self.assertEqual(r["fuente_stats"], "Claude (StatsHub + bet365)")

    def test_no_publicado_y_bot(self):
        import registro_picks as R
        post = {"id": "2026-12-17-pick-seguro-2", "fecha": "2026-12-17T19:00", "sel": ["1|Total - Home|Over 0.5"],
                "cuotas": [1.5], "caducada": "no pasa el listón", "_de": "auto"}
        with mock.patch.object(R, "_posts", return_value=[post]), mock.patch.object(R, "linea_feed", return_value=(None, None)), \
                mock.patch.object(R, "resultado_sel", return_value="rojo"), mock.patch.object(R, "partido", return_value=(None, {})):
            r = R.construir(previo={})[post["id"]]
        self.assertFalse(r["publicado"])
        self.assertEqual(r["motivo_no_publicado"], "no pasa el listón")
        self.assertIsNone(r["cuota_correcta"])
        self.assertEqual(r["fuente_stats"], "bot (picks_datos / API-Football)")

    def test_resultado_post(self):
        import registro_picks as R
        with mock.patch.object(R, "resultado_sel", side_effect=["verde", "rojo"]):
            self.assertEqual(R.resultado_post(["a", "b"]), "rojo")
        with mock.patch.object(R, "resultado_sel", side_effect=["verde", "pendiente"]):
            self.assertEqual(R.resultado_post(["a", "b"]), "pendiente")


class Calibracion(unittest.TestCase):
    def reg(self, n, prob, aciertos, fam="goles", cuota=1.5):
        return {f"p{fam}{i}": {"resultado": "verde" if i < aciertos else "rojo", "prob_estimada": prob, "familia": fam,
                                "cuota": cuota, "publicado": True, "competicion": "LaLiga"} for i in range(n)}

    def test_sobreestimacion_propone_subir(self):
        import calibracion as C
        a = C.analisis(self.reg(10, 0.80, 5))
        txt = " ".join(C.propuestas(a))
        self.assertIn("sobreestimamos", txt)
        self.assertIn("goles", txt)

    def test_cada_40_o_domingo(self):
        import calibracion as C
        self.assertTrue(C.toca(t("12:00", "2026-12-17"), 45, {"n": 0}))
        self.assertFalse(C.toca(t("12:00", "2026-12-17"), 10, {"n": 0}))
        self.assertTrue(C.toca(t("12:00", "2026-12-20"), 10, {"n": 5}))                     # domingo
        self.assertFalse(C.toca(t("12:00", "2026-12-20"), 10, {"n": 5, "dia": "2026-12-20"}))


class SelectorV2(unittest.TestCase):
    def hist(self):
        def pj(i, casa, gf, gc, c, cr):
            yo, el = {"id": 1, "nombre": "A"}, {"id": 100 + i, "nombre": "R"}
            return {"goles": [gf, gc] if casa else [gc, gf], "descanso": None, "local": yo if casa else el,
                    "visitante": el if casa else yo, "stats": {"1": {"corners": c}, str(100 + i): {"corners": cr}}}
        return {1: [pj(i, i % 2 == 0, 2, 0, 7, 2) for i in range(12)]}

    def test_casa_fuera_separados(self):
        import selector_v2 as S
        h = self.hist()
        casa, fuera = S.filas_venue(h, 1, True), S.filas_venue(h, 1, False)
        self.assertEqual(len(casa), 6)
        self.assertEqual(len(fuera), 6)

    def test_prob_como_claude(self):
        import selector_v2 as S
        self.assertAlmostEqual(S.prob_claude(0.9, 0.7), 0.81, places=3)

    def test_mas_corners(self):
        import selector_v2 as S
        fl, fv, txt, lado = S.reglas_nuevas("Corners 1x2", "Home", "Sevilla", "Racing")
        self.assertEqual(lado, "local")
        self.assertTrue(fl({"c": 7, "cr": 2}))
        self.assertTrue(fv({"c": 2, "cr": 7}))
        self.assertIn("más córners", txt)

    def test_plan_cupos(self):
        import selector_v2 as S
        cs = [{"partido_id": i, "mercado": "Total - Home", "opcion": "Over 0.5"} for i in range(4)]
        self.assertEqual(len(S.plan(cs)), 2)   # como mucho 2 del mismo tipo

    def test_no_activo(self):
        """El selector nuevo no lo llama nadie para publicar hasta que Marcos diga."""
        import subprocess
        r = subprocess.run(["grep", "-rl", "selector_v2", "--include=*.py", "."], capture_output=True, text=True,
                           cwd=Path(__file__).resolve().parents[1])
        usan = {x.strip("./") for x in r.stdout.split() if "tests/" not in x}
        # 16/12 tarde: selector_v2_paralelo solo lo apunta (una semana en paralelo, sin publicar)
        self.assertTrue(usan <= {"selector_v2.py", "tabla_manana.py", "selector_v2_paralelo.py"}, usan)


if __name__ == "__main__":
    unittest.main()
