"""16/12 (SEGUNDA ORDEN de Marcos): anti-duplicados central, escalera + pick del mismo partido, timing bot/Claude,
mismas reglas para todos, límites flexibles, líneas que faltan en el feed, día flojo, jugador con alineación."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from bot import MADRID

DIA = "2026-12-17"


def pub(pid, sel, hora="12:00", origen="bot", **kw):
    return dict({"id": pid, "sel": [sel], "fecha": f"{DIA}T{hora}", "enviado": f"{DIA}T{hora}", "mensaje_id": 1,
                 "origen": origen}, **kw)


class AntiDuplicados(unittest.TestCase):
    def test_mismo_partido_misma_familia(self):
        import filtros as F
        ya = [pub("2026-12-17-pick-seguro", "10|Total - Home|Over 0.5")]
        self.assertIn("goles/resultado", F.ya_existe_publicado(10, "Match Winner", DIA, ya, opcion="Home"))
        self.assertIn("misma selección", F.ya_existe_publicado(10, "Total - Home", DIA, ya, opcion="Over 0.5"))
        self.assertIsNone(F.ya_existe_publicado(10, "Home Corners Over/Under", DIA, ya, opcion="Over 3.5"))
        self.assertIsNone(F.ya_existe_publicado(11, "Total - Home", DIA, ya, opcion="Over 0.5"))   # otro partido
        self.assertIsNone(F.ya_existe_publicado(10, "Total - Home", "2026-12-18", ya, opcion="Over 0.5"))   # otro día

    def test_escalera_r_hereda_el_bloqueo(self):
        import filtros as F
        esc = pub("2026-12-17-escalera", "1|Double Chance|Draw/Away")
        r2 = {"id": "2026-12-17-escalera-r", "sel": ["2|Away Corners Over/Under|Over 2.5"], "fecha": f"{DIA}T11:19"}
        self.assertIsNotNone(F.escalera_duplicada(r2, [esc]))
        self.assertIsNone(F.escalera_duplicada(r2, []))   # el original borrado no entra en «publicados»
        self.assertIsNotNone(F.revisar(dict(r2, ok_marcos=True), [esc])[1])

    def test_mismo_origen_no_importa(self):
        import filtros as F
        ya = [pub("2026-12-17-pick-claude-x", "10|Total - Home|Over 0.5", origen="claude")]
        for origen in ("bot", "claude", "tipster"):
            p = {"id": f"2026-12-17-pick-{origen}", "sel": ["10|Both Teams Score|Yes"], "cuotas": [1.6],
                 "fecha": f"{DIA}T19:00", "origen": origen, "ok_marcos": True}
            self.assertEqual(F.revisar(p, ya)[0], "no", origen)


class EscaleraYPick(unittest.TestCase):
    def test_familias_distintas_si_iguales_no(self):
        import filtros as F
        esc = pub("2026-12-17-escalera", "1639883|Away Corners Over/Under|Over 2.5", hora="11:19")
        mcto = {"id": "2026-12-17-pick-claude-mctominay", "sel": ["1639883|Home Player Shots|Scott McTominay - 3"],
                "fecha": f"{DIA}T19:55"}
        self.assertIsNone(F.mismo_partido(mcto, [esc]))            # córners + remates: sí
        cor = {"id": "2026-12-17-pick-x", "sel": ["1639883|Home Corners Over/Under|Over 5.5"], "fecha": f"{DIA}T19:55"}
        self.assertIsNotNone(F.mismo_partido(cor, [esc]))          # córners + córners: no
        otro = pub("2026-12-17-pick-y", "1639883|Total - Home|Over 0.5", hora="12:00")
        tercero = {"id": "2026-12-17-pick-z", "sel": ["1639883|Player Fouls Committed|X - 1"], "fecha": f"{DIA}T20:00"}
        self.assertIn("ya hay 2", F.mismo_partido(tercero, [esc, otro]))   # como mucho 2 del partido


class Timing(unittest.TestCase):
    def test_bot_espera_si_claude_acaba_de_publicar(self):
        import filtros as F
        ahora = datetime.fromisoformat(f"{DIA}T12:05").replace(tzinfo=MADRID)
        manual = pub("2026-12-17-pick-claude-x", "5|Total - Home|Over 0.5", hora="12:00", origen="claude")
        self.assertEqual(F.manual_reciente([manual], ahora), manual["id"])
        self.assertIsNone(F.manual_reciente([manual], ahora + timedelta(minutes=10)))
        bot = {"id": "2026-12-17-pick-seguro", "sel": ["9|Total - Home|Over 0.5"], "cuotas": [1.5], "fecha": f"{DIA}T12:06",
               "_auto": True, "prob_estimada": 0.9}
        self.assertEqual(F.revisar(bot, [manual], [], ahora)[0], "espera")

    def test_manual_cancela_al_bot_del_mismo_concepto(self):
        import filtros as F
        manual = {"id": "2026-12-17-pick-claude-x", "sel": ["5|Total - Home|Over 0.5"], "fecha": f"{DIA}T19:00",
                  "origen": "claude"}
        bot = {"id": "2026-12-17-pick-seguro-2", "sel": ["5|Goals Over/Under|Over 1.5"], "fecha": f"{DIA}T12:30"}
        self.assertEqual(F.manual_tapa(bot, [manual]), manual["id"])
        esc_bot = {"id": "2026-12-17-escalera", "sel": ["7|Double Chance|Draw/Away"], "fecha": f"{DIA}T11:00",
                   "origen": "analista"}
        esc_r = {"id": "2026-12-17-escalera-r", "sel": ["8|Total - Away|Over 0.5"], "fecha": f"{DIA}T11:10", "origen": "claude"}
        self.assertEqual(F.manual_tapa(esc_bot, [esc_r]), esc_r["id"])
        self.assertIsNone(F.manual_tapa(manual, [manual]))


class MismasReglasCalidad(unittest.TestCase):
    def test_bot_se_para_claude_y_tipster_esperan_ok(self):
        import filtros as F
        malo = {"sel": ["5|Total - Home|Over 0.5"], "cuotas": [1.5], "fecha": f"{DIA}T19:00", "prob_estimada": 0.60}
        self.assertEqual(F.revisar(dict(malo, id="2026-12-17-pick-seguro", _auto=True), [])[0], "no")
        self.assertEqual(F.revisar(dict(malo, id="2026-12-17-pick-claude-a", origen="claude"), [])[0], "requiere_ok")
        self.assertEqual(F.revisar(dict(malo, id="2026-12-17-pick-tip-1", origen="tipster"), [])[0], "requiere_ok")
        self.assertEqual(F.revisar(dict(malo, id="2026-12-17-pick-claude-a", origen="claude", ok_marcos=True), [])[0], "ok")

    def test_escalera_calidad_por_su_rango(self):
        import filtros as F
        self.assertIsNotNone(F.calidad({"id": "2026-12-17-escalera", "cuotas": [1.40]}))
        self.assertIsNone(F.calidad({"id": "2026-12-17-escalera", "cuotas": [1.95]}))


class Limites(unittest.TestCase):
    def test_dia_grande_relaja_cantidad_no_calidad(self):
        import sistema_picks as SP
        with mock.patch("grandes_ligas.dia_grande", return_value=True):
            self.assertEqual(SP.limites(DIA), (7, 3))
        with mock.patch("grandes_ligas.dia_grande", return_value=False):
            self.assertEqual(SP.limites(DIA), (SP.MAX_DIA, SP.MAX_POR_TIPO))
        self.assertEqual(SP.LISTON, 0.75)   # el listón no se toca

    def test_dia_flojo(self):
        import grandes_ligas as G
        with mock.patch.object(G, "_calendario", return_value=({}, {DIA: 3}, {})):
            self.assertTrue(G.dia_flojo(DIA))
            self.assertFalse(G.dia_grande(DIA))
        with mock.patch.object(G, "_calendario", return_value=({}, {DIA: 2}, {DIA: 6})):
            self.assertFalse(G.dia_flojo(DIA))
            self.assertTrue(G.dia_grande(DIA))


class ListonPorMercado(unittest.TestCase):
    def test_cada_mercado_su_liston(self):
        import selector_v2 as S
        self.assertEqual(S.liston("Match Winner", "Home"), 0.78)
        self.assertEqual(S.liston("Total - Home", "Over 0.5"), 0.75)
        self.assertGreaterEqual(S.liston("Results/Both Teams Score", "Home/Yes"), 0.80)


class LineaSinFeed(unittest.TestCase):
    def test_linea_que_falta_se_apunta(self):
        import registro_picks as R
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "proximos").mkdir()
            (Path(d) / "proximos" / "1639883.json").write_text(json.dumps({"cuotas": {"Away Corners Over/Under": [
                ["Over 3.5", "1.90"], ["Under 3.5", "1.80"]]}}), encoding="utf-8")
            with mock.patch.object(R, "DATOS", Path(d)):
                c, nota = R.linea_feed("1639883|Away Corners Over/Under|Over 2.5")
                self.assertIsNone(c)
                self.assertIn("Over 2.5", nota)
                self.assertIn("Over 3.5", nota)
                self.assertEqual(R.linea_feed("1639883|Away Corners Over/Under|Over 3.5")[0], 1.90)
                self.assertEqual(R.linea_feed("999|Away Corners Over/Under|Over 3.5"), (None, None))

    def test_registro_marca_cuota_incorrecta_con_nota(self):
        import registro_picks as R
        post = {"id": "2026-12-17-escalera-r2", "fecha": f"{DIA}T11:19", "sel": ["1|Away Corners Over/Under|Over 2.5"],
                "cuotas": [1.4], "origen": "analista", "mensaje_id": 893}
        with mock.patch.object(R, "_posts", return_value=[post]), \
                mock.patch.object(R, "linea_feed", return_value=(None, "la línea Over 2.5 no viene en el feed")), \
                mock.patch.object(R, "resultado_sel", return_value="pendiente"), \
                mock.patch.object(R, "partido", return_value=("Nápoles – Fiorentina", {})):
            r = R.construir(previo={})[post["id"]]
        self.assertIs(r["cuota_correcta"], False)
        self.assertIn("no viene en el feed", r["notas"])
        self.assertIn("no viene en el feed", r["linea_sin_feed"])


class JugadorConAlineacion(unittest.TestCase):
    def test_sin_alineacion_no_sale(self):
        import alineacion_tg as A
        p = {"id": "x-pick-claude-j", "sel": ["1|Home Player Shots|Scott McTominay - 3"]}
        ini = datetime.fromisoformat(f"{DIA}T21:00").replace(tzinfo=MADRID)
        with mock.patch.object(A, "inicio", return_value=ini), mock.patch.object(A, "titulares", return_value=None):
            self.assertEqual(A.estado(p, ini - timedelta(minutes=90))[0], "espera")   # antes de 70 min: espera
            self.assertEqual(A.estado(p, ini - timedelta(minutes=30))[0], "espera")   # sin once aún: espera
            self.assertEqual(A.estado(p, ini - timedelta(minutes=5))[0], "no")        # a 10 min sin once: no sale


if __name__ == "__main__":
    unittest.main()


class PausaTelegram(unittest.TestCase):
    def test_para_lo_nuevo_no_los_verdes(self):
        import publicar_telegram as PT
        c = {"pausa_telegram": True}
        self.assertTrue(PT.pausa_contenido({"id": "2026-12-16-pick-claude-x"}, c))
        self.assertTrue(PT.pausa_contenido({"id": "2026-12-16-escalera-r3"}, c))
        self.assertFalse(PT.pausa_contenido({"id": "2026-12-16-verde-auto-x", "verde_de": "x"}, c))
        self.assertFalse(PT.pausa_contenido({"id": "2026-12-16-balance-auto"}, c))
        self.assertFalse(PT.pausa_contenido({"id": "2026-12-16-pick-claude-x"}, {}))
        self.assertFalse(PT.pausa_contenido({"id": "2026-12-16-pick-claude-x", "ok_marcos": True}, c))


class PostSinTexto(unittest.TestCase):
    def test_no_tumba_el_bucle(self):
        src = open(Path(__file__).resolve().parents[1] / "publicar_telegram.py", encoding="utf-8").read()
        self.assertIn('if not p.get("texto"):', src)
