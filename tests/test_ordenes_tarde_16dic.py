"""16/12 tarde · órdenes de Marcos para arreglar Telegram (puntos 1-12).
1-2 nada sale sin su ✅ (ni la escalera a las 10:30); 3 picks de 1,40 a 1,80; 4-5 sin dobles ni relleno; 6 cuota de bet365
otra vez antes de salir; 9 si cambia un dato de algo aprobado, se le enseña otra vez; 10 sin «Juega con cabeza»;
2 ❌ a la escalera → no se prepara otra; 11 selector_v2 en paralelo."""
import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from zoneinfo import ZoneInfo

MADRID = ZoneInfo("Europe/Madrid")


def t(hm, dia="2026-12-17"):
    return datetime.fromisoformat(f"{dia}T{hm}").replace(tzinfo=MADRID)


class Visto(unittest.TestCase):
    def test_necesita_visto(self):
        import visto as V
        self.assertTrue(V.necesita_visto({"id": "2026-12-17-pick-seguro-2", "sel": ["1|Match Winner|Home"]}))
        self.assertTrue(V.necesita_visto({"id": "2026-12-17-escalera", "sel": ["1|Match Winner|Home"]}))
        self.assertTrue(V.necesita_visto({"id": "2026-12-17-pick-tip-1", "origen": "tipster"}))
        self.assertFalse(V.necesita_visto({"id": "2026-12-17-verde-auto-x", "verde_de": "a", "sel": ["1|a|b"]}))
        self.assertFalse(V.necesita_visto({"id": "2026-12-17-resumen", "sel": ["1|a|b"]}))
        self.assertFalse(V.necesita_visto({"id": "2026-12-17-loca-th-1000-x50", "sel": ["1|a|b"], "solo_en": ["threads"]}))

    def test_huella_sin_cuotas(self):
        import visto as V
        a = "🍀 Gana el Betis @1,62\n💶 10,00€ → 16,20€"
        self.assertEqual(V.huella(a), V.huella(a.replace("1,62", "1,58").replace("16,20", "15,80")))
        self.assertNotEqual(V.huella("en 8 de sus últimos 10"), V.huella("en 9 de sus últimos 10"))

    def test_ok_marcos_vale_hasta_que_cambia_el_texto(self):
        # punto 9: el 8→9 de la Fiorentina se corrigió después de su OK y salió sin que lo viera
        import visto as V
        p = {"id": "x-pick-claude-a", "texto": "al Nápoles 3+ córners en 8 de 10", "ok_marcos": True}
        V.registrar(p, t("13:00"))
        self.assertTrue(V.aprobado(p, {}))
        p["texto"] = "al Nápoles 3+ córners en 9 de 10"
        self.assertTrue(V.registrar(p, t("13:30")))
        self.assertFalse(V.aprobado(p, {}))
        self.assertFalse(V.aprobado(p, {"aprobados": {"x-pick-claude-a": "2026-12-17T13:10"}}))   # ✅ de antes
        self.assertTrue(V.aprobado(p, {"aprobados": {"x-pick-claude-a": "2026-12-17T13:31"}}))    # ✅ nuevo
        self.assertIn("Ha cambiado", p["aviso"])

    def test_aprobado_antes_de_registrar_vale(self):
        import visto as V
        p = {"id": "x-escalera", "texto": "escalera"}
        V.registrar(p, t("10:40"))
        self.assertTrue(V.aprobado(p, {"aprobados": {"x-escalera": "2026-12-17T10:31"}}))
        self.assertFalse(V.aprobado(p, {}))

    def test_quitar_etiquetas(self):
        import visto as V
        txt = "Pick\n\n🧠 Stake 4/10\n🔞 Juega con cabeza\n🟡 Pick de menor confianza"
        self.assertEqual(V.quitar_etiquetas(txt), "Pick\n\n🧠 Stake 4/10")

    def test_toca_previa(self):
        import visto as V
        bot = {"id": "2026-12-17-pick-seguro-2", "fecha": "2026-12-17T18:00"}
        self.assertFalse(V.toca_previa(bot, t("10:00")))
        self.assertTrue(V.toca_previa(bot, t("10:25")))
        self.assertFalse(V.toca_previa(bot, t("10:30", "2026-12-16")))   # de mañana, no
        claude = {"id": "2026-12-17-pick-claude-x", "fecha": "2026-12-17T18:00"}
        self.assertTrue(V.toca_previa(claude, t("09:00")))


class CuotaAlSalir(unittest.TestCase):
    def post(self, cuota, pid="2026-12-17-pick-seguro-2", sel="1|Match Winner|Home"):
        return {"id": pid, "sel": [sel], "cuotas": [cuota],
                "texto": f"🍀 Gana el Betis @{cuota:.2f}\n💶 20,00€ → {cuota * 20:.2f}€".replace(".", ",")}

    def feed(self, c):
        return lambda fid: {"Match Winner": {"Home": c}}

    def test_igual(self):
        import cuota_al_salir as CS
        self.assertEqual(CS.revisar(self.post(1.62), t("18:00"), self.feed(1.63))[0], "ok")

    def test_corregida(self):
        import cuota_al_salir as CS
        r, (texto, cuotas, vieja, nueva) = CS.revisar(self.post(1.62), t("18:00"), self.feed(1.55))
        self.assertEqual(r, "corregida")
        self.assertIn("@1,55", texto)
        self.assertIn("20,00€ → 31,00€", texto)
        self.assertEqual(cuotas, [1.55])

    def test_baja_de_140_no_sale(self):
        import cuota_al_salir as CS
        self.assertEqual(CS.revisar(self.post(1.45), t("18:00"), self.feed(1.36))[0], "no")

    def test_escalera_fuera_de_rango(self):
        import cuota_al_salir as CS
        p = self.post(1.85, pid="2026-12-17-escalera")
        self.assertEqual(CS.revisar(p, t("18:00"), self.feed(1.70))[0], "revisar")
        self.assertEqual(CS.revisar(p, t("18:00"), self.feed(1.95))[0], "corregida")

    def test_linea_que_no_esta_en_el_feed(self):
        import cuota_al_salir as CS
        p = self.post(1.40, sel="1|Home Corners Over/Under|Over 2")
        self.assertEqual(CS.revisar(p, t("18:00"), lambda fid: {})[0], "sin_linea")
        p["cuota_comprobada"] = "2026-12-17T15:30"   # Claude la miró en bet365 hace 2,5 h
        self.assertEqual(CS.revisar(p, t("18:00"), lambda fid: {})[0], "ok")
        p["cuota_comprobada"] = "2026-12-17T12:00"   # hace 6 h: ya no vale
        self.assertEqual(CS.revisar(p, t("18:00"), lambda fid: {})[0], "sin_linea")

    def test_crear_apuesta_de_un_partido(self):
        import cuota_al_salir as CS
        p = {"id": "x-pick-tip-1", "sel": ["1|Match Winner|Home", "1|Goals Over/Under|Over 1.5"], "cuotas": [1.3, 1.2],
             "texto": "x"}
        self.assertEqual(CS.revisar(p, t("18:00"), self.feed(1.3))[0], "sin_linea")


class CuotasYSinRelleno(unittest.TestCase):
    def test_180_maximo(self):
        import sistema_picks as SP
        self.assertEqual(SP.CUOTA, (1.40, 1.80))
        self.assertIn("fuera", SP.evaluar("1|Match Winner|Home", 1.85, 0.95)["motivo"])

    def test_ni_dobles_ni_relleno(self):
        import sistema_picks as SP
        posts = [{"id": f"2026-12-14-pick-seguro-{i}", "_auto": True, "sel": [s], "cuotas": [c], "prob_estimada": p}
                 for i, (s, c, p) in enumerate([("1|Total - Home|Over 0.5", 1.45, 0.85), ("2|Match Winner|Home", 1.60, 0.70),
                                                ("3|Match Winner|Home", 1.25, 0.95), ("4|Match Winner|Home", 1.28, 0.95)], 1)]
        plan = SP.plan_dia("2026-12-14", posts)
        self.assertEqual({v[0] for v in plan.values()}, {"sale", "no"})
        self.assertEqual(plan["2026-12-14-pick-seguro-1"][0], "sale")
        self.assertEqual(plan["2026-12-14-pick-seguro-2"][0], "no")
        self.assertEqual(plan["2026-12-14-pick-seguro-3"][0], "no")

    def test_sin_juega_con_cabeza_en_plantillas(self):
        raiz = Path(__file__).resolve().parent.parent
        for f in ("plantillas.py", "cazador.py", "sistema_picks.py"):
            src = (raiz / f).read_text(encoding="utf-8")
            self.assertNotIn('"🔞 Juega con cabeza"', src, f)
            self.assertNotIn("\\n\\n🔞 Juega con cabeza", src, f)


class EscaleraRechazada(unittest.TestCase):
    def test_rechazada(self):
        import escalera as E
        c = {"cancelados": ["2026-12-17-escalera-r2"]}
        self.assertTrue(E.rechazada("2026-12-17", c))
        self.assertFalse(E.rechazada("2026-12-18", c))
        self.assertFalse(E.rechazada("2026-12-17", {"cancelados": ["2026-12-17-pick-seguro-2"]}))

    def test_proponer_no_repone_tras_un_no(self):
        import escalera as E
        import proponer_escalera as PE
        with mock.patch.object(E, "rechazada", return_value=True):
            with self.assertRaises(ValueError):
                PE.proponer("2026-12-17", 999, "Goals Over/Under", "Over 2.5", 1.95, "x", "y", "21:00")

    def test_aviso_sin_escalera_no_salta(self):
        import avisos
        self.assertIsNone(avisos.sin_escalera_hoy({"rechazadas": ["2026-12-17"]}, t("12:00")))


class SelectorParalelo(unittest.TestCase):
    def test_no_publica_y_compara(self):
        import selector_v2_paralelo as P
        with tempfile.TemporaryDirectory() as d, mock.patch.object(P, "CARPETA", Path(d)), \
                mock.patch.object(P, "foto_del_dia", return_value={"dia": "2026-12-17", "nuevo": [{"sel": "1|a|b"}],
                                                                    "actual": [{"sel": "2|a|b"}, {"sel": "3|a|b"}],
                                                                    "escalera_nueva": {"sel": "4|a|b"}}):
            self.assertIsNone(P.main(t("09:59")))
            self.assertIsNotNone(P.main(t("10:01")))
            self.assertIsNone(P.main(t("12:00")))   # una vez al día
            res = {"1|a|b": "verde", "2|a|b": "rojo", "3|a|b": "verde", "4|a|b": "pendiente"}
            with mock.patch.object(P, "leer", side_effect=lambda f, d=None: {} if "registro" in str(f) else
                                   (json.loads(Path(f).read_text()) if Path(f).exists() else d)):
                tabla = P.comparar("2026-12-17", "2026-12-17", resolver=lambda s: res.get(s, "pendiente"))
        self.assertIn("| 2026-12-17 | 1/1 | 1/2 |", tabla)


class PublicarConVisto(unittest.TestCase):
    """Simulación de publicar_telegram (sin enviar nada): un pick de Claude sin ✅ prepara la vista previa y no sale;
    con ✅ sale a su hora; si se cambia el texto después del ✅, no sale y se prepara otra vista previa."""

    def setUp(self):
        import publicar_telegram as PT
        self.PT = PT
        self.d = tempfile.TemporaryDirectory()
        r = Path(self.d.name)
        self.cola, self.auto, self.env, self.ctrl = r / "cola.json", r / "auto.json", r / "enviados.json", r / "control.json"
        self.auto.write_text("[]", encoding="utf-8")
        self.env.write_text("{}", encoding="utf-8")
        self.ctrl.write_text(json.dumps({"cancelados": [], "aprobados": {}}), encoding="utf-8")
        self.post = {"id": "2026-12-17-pick-claude-test", "fecha": "2026-12-17T18:00", "origen": "claude",
                     "sel": ["999999|Match Winner|Home"], "cuotas": [1.62], "sin_tarjeta": True, "solo_en": ["telegram"],
                     "texto": "Pick de prueba\n\n🍀 Gana el Betis @1,62\n\n🔎 Por qué: dato\n\n🧠 Stake 4/10\n🔞 Juega con cabeza"}
        self.cola.write_text(json.dumps([self.post]), encoding="utf-8")
        self.enviados = []

    def tearDown(self):
        self.d.cleanup()

    def correr(self, hm):
        PT = self.PT
        ahora = t(hm)

        class Reloj(datetime):
            @classmethod
            def now(cls, tz=None):
                return ahora

        def api(token, metodo, datos=None, archivo=None, **k):
            if metodo in ("sendMessage", "sendPhoto"):
                self.enviados.append((metodo, datos))
                return {"result": {"message_id": 1000 + len(self.enviados)}}
            return {"result": {"id": 1, "username": "b", "status": "administrator", "can_post_messages": True}}

        env = {k: v for k, v in os.environ.items() if k != "API_FOOTBALL_KEY"}
        env.update(TELEGRAM_TOKEN="x", TELEGRAM_CANAL="-100")
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(PT, "COLA", self.cola), \
                mock.patch.object(PT, "AUTOS", [self.auto]), mock.patch.object(PT, "ENVIADOS", self.env), \
                mock.patch.object(PT, "CONTROL", self.ctrl), mock.patch.object(PT, "api", api), \
                mock.patch.object(PT, "datetime", Reloj), mock.patch.object(PT, "comprobar", lambda *a: None), \
                mock.patch.object(PT, "espera_buenos_dias", lambda *a: False), \
                mock.patch("filtros.manual_reciente", lambda *a, **k: None), \
                mock.patch("grandes_ligas.fuera_de_grandes", lambda *a, **k: False), \
                mock.patch("sistema_picks.apuntar", lambda *a, **k: None):   # no tocar la calibración de verdad
            PT.main()
        return json.loads(self.cola.read_text(encoding="utf-8"))[0]

    def aprobar(self, hm):
        c = json.loads(self.ctrl.read_text(encoding="utf-8"))
        c["aprobados"][self.post["id"]] = f"2026-12-17T{hm}"
        self.ctrl.write_text(json.dumps(c), encoding="utf-8")

    def test_flujo(self):
        p = self.run_previa()
        # aprobado a las 10:40: sale a SU hora (18:00), no al momento
        self.aprobar("10:40")
        p = self.correr("10:45")
        self.assertFalse(p.get("mensaje_id"))
        p = self.correr("18:00")
        self.assertTrue(p.get("mensaje_id"))
        canal = [d for m, d in self.enviados if str(d.get("chat_id")) == "-100"]
        self.assertEqual(len(canal), 1)
        self.assertNotIn("Juega con cabeza", canal[0].get("text") or canal[0].get("caption"))

    def run_previa(self):
        p = self.correr("09:30")
        self.assertFalse(p.get("mensaje_id"))
        self.assertTrue(p.get("requiere_ok"))
        self.assertEqual(p.get("previa_hash"), p.get("visto_hash"))
        self.assertIn("✅ Publicar", p["aviso"])
        self.assertNotIn("Juega con cabeza", p["texto_aviso"])
        self.assertFalse([d for m, d in self.enviados if str(d.get("chat_id")) == "-100"])   # nada al canal
        return p

    def test_cambio_tras_el_ok(self):
        self.run_previa()
        self.aprobar("10:40")
        cola = json.loads(self.cola.read_text(encoding="utf-8"))
        cola[0]["texto"] = cola[0]["texto"].replace("dato", "otro dato")   # el 8→9 de la Fiorentina
        self.cola.write_text(json.dumps(cola), encoding="utf-8")
        p = self.correr("18:00")
        self.assertFalse(p.get("mensaje_id"))
        self.assertIn("Ha cambiado", p["aviso"])
        self.assertEqual(p["previa_hash"], p["visto_hash"])   # nueva vista previa para Operaciones
        self.aprobar("18:01")
        p = self.correr("18:02")
        self.assertTrue(p.get("mensaje_id"))

    def test_rechazado_no_sale(self):
        self.run_previa()
        c = json.loads(self.ctrl.read_text(encoding="utf-8"))
        c["cancelados"].append(self.post["id"])
        self.ctrl.write_text(json.dumps(c), encoding="utf-8")
        p = self.correr("18:00")
        self.assertFalse(p.get("mensaje_id"))

    def test_pausa_sigue(self):
        c = json.loads(self.ctrl.read_text(encoding="utf-8"))
        c["pausa_telegram"] = True
        self.ctrl.write_text(json.dumps(c), encoding="utf-8")
        cola = json.loads(self.cola.read_text(encoding="utf-8"))
        cola[0]["id"] = "2026-12-17-buenos-dias-x"   # contenido nuevo que no es pick: en pausa no sale
        cola[0].pop("sel")
        self.cola.write_text(json.dumps(cola), encoding="utf-8")
        p = self.correr("18:00")
        self.assertFalse(p.get("mensaje_id"))


class PostSinTextoSigue(unittest.TestCase):
    def test_sin_texto_se_salta(self):
        src = (Path(__file__).resolve().parent.parent / "publicar_telegram.py").read_text(encoding="utf-8")
        self.assertIn('if not p.get("texto"):', src)


if __name__ == "__main__":
    unittest.main()
