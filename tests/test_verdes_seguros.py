"""12/11 (Marcos: «los acertados que los suba de una ni pregunte, pero tiene que estar seguro; si no, que me lo mande
y lo corrijo contigo»)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import verdes_auto as V


def pick(**k):
    return {"texto": "Gana Bélgica", "cuota": 1.8, "estado": "verde", "definitivo": True, "estado_partido": "FT", **k}


class VerdesSeguros(unittest.TestCase):
    def test_dudas(self):
        self.assertIsNone(V.dudas({"cuota": 1.6, "picks": [pick(), pick()]}))
        self.assertIn("baja", V.dudas({"cuota": 1.11, "picks": [pick()]}))            # Bélgica marca @1,11
        self.assertIn("confirmado", V.dudas({"cuota": 1.6, "picks": [pick(definitivo=False)]}))
        self.assertIn("anulada", V.dudas({"cuota": 1.6, "picks": [pick(), pick(estado="anulada")]}))
        self.assertIn("cuota", V.dudas({"cuota": None, "picks": [pick()]}))
        self.assertIn("boleto", V.dudas({"cuota": 2.0, "picks": [pick()]}, boleto=True))
        # 13/11: combi copiada con 2 patas del mismo partido (cuota multiplicada falsa @2,37)
        mismo = [pick(partido_id=9), pick(partido_id=9)]
        self.assertIn("mismo partido", V.dudas({"id": "x-combi-tip-1", "cuota": 2.37, "picks": mismo}))

    def correr(self, publicados, cola=None):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "docs").mkdir()
            (d / "publicaciones" / "media").mkdir(parents=True)
            (d / "docs" / "datos.json").write_text(json.dumps({"publicados_hoy": publicados}))
            # 18/12: verdes_auto solo celebra posts que salieron; aquí los originales cuentan como publicados
            cola = [dict(x, mensaje_id=x.get("mensaje_id", 1)) if not (x.get("caducada") or x.get("verde_de")) else x
                    for x in (cola or [])]
            (d / "publicaciones" / "cola.json").write_text(json.dumps(cola))
            with mock.patch.multiple(V, RAIZ=d, COLA=d / "publicaciones" / "cola.json", ESTADO=d / "verdes.json",
                                     ESPERA=d / "espera.json", MEDIA=d / "publicaciones" / "media", DATOS=d), \
                    mock.patch.dict(sys.modules, {"playwright.sync_api": None}):
                V.main()
            todo = json.loads((d / "publicaciones" / "cola.json").read_text())
            self.grupo = next((p for p in todo if "-verde-grupo-" in p["id"]), None)
            return {p["verde_de"]: p for p in todo if p.get("verde_de")}

    def test_seguro_sale_solo_y_dudoso_pide_ok(self):
        cola = [{"id": "2026-11-12-pick-tip-1", "texto": "🍀 Bélgica marca @1,11"},
                {"id": "2026-11-12-escalera", "texto": "🪜 Escalera\n\n🍀 Gana Bélgica @1,80"}]
        out = self.correr([
            {"id": "2026-11-12-escalera", "titulo": "Reto escalera", "estado": "verde", "picks": [pick()]},
            {"id": "2026-11-12-pick-tip-1", "titulo": "Pick", "estado": "verde",
             "picks": [pick(texto="Bélgica marca", cuota=1.11)]},
        ], cola)
        self.assertFalse(out["2026-11-12-escalera"].get("requiere_ok"))
        self.assertTrue(out["2026-11-12-pick-tip-1"]["requiere_ok"])
        self.assertIn("baja", out["2026-11-12-pick-tip-1"]["aviso"])
        self.assertIsNone(self.grupo)   # uno seguro solo: no hay grupo

    def test_varios_verdes_uno_cada_10_min(self):   # 17/11: «una a una cada 10 min» (antes, 12/11, una foto en conjunto)
        cola = [{"id": "2026-11-12-escalera", "texto": "🍀 Gana Bélgica @1,80"},
                {"id": "2026-11-12-pick-seguro", "texto": "🍀 Gana el Albacete @1,53"}]
        out = self.correr([
            {"id": "2026-11-12-escalera", "titulo": "Reto escalera", "estado": "verde", "picks": [pick()]},
            {"id": "2026-11-12-pick-seguro", "titulo": "Pick", "estado": "verde",
             "picks": [pick(texto="Gana el Albacete", cuota=1.53)]},
        ], cola)
        self.assertIsNone(self.grupo)
        fechas = sorted(p["fecha"] for p in (out["2026-11-12-escalera"], out["2026-11-12-pick-seguro"]))
        from datetime import datetime
        dif = datetime.fromisoformat(fechas[1]) - datetime.fromisoformat(fechas[0])
        self.assertEqual(dif.total_seconds(), 240)   # 13/12: cada 4 min

    def test_familia_partida_lleva_verde_en_threads(self):   # 15/11: Inglaterra remates sin verde en Threads
        cola = [{"id": "2026-11-15-pick-tip-1446", "texto": "🍀 Inglaterra: más de 3,5 remates a puerta @1,80",
                 "solo_en": ["instagram"], "redes": {"instagram": "1"}},
                {"id": "2026-11-15-pick-tip-1446-e", "texto": "🍀 Inglaterra: más de 3,5 remates a puerta @1,80",
                 "solo_en": ["telegram", "threads"], "enviado": "2026-11-15T14:46", "redes": {"threads": "2"}}]
        out = self.correr([{"id": "2026-11-15-pick-tip-1446", "titulo": "Pick", "estado": "verde", "cuota": 1.8,
                            "picks": [pick(texto="Inglaterra: más de 3,5 remates a puerta", cuota=1.8)]}], cola)
        self.assertIn("2026-11-15-pick-tip-1446-e", out)
        self.assertEqual(out["2026-11-15-pick-tip-1446-e"]["solo_en"], ["threads"])

    def test_familia_partida_un_solo_verde_en_telegram(self):   # 20/11: Kolding y Bayern, dos verdes en Telegram
        cola = [{"id": "2026-11-20-pick-tip-1448", "texto": "🍀 Ambos marcan en Kolding–Aalborg @1,57",
                 "solo_en": ["instagram"], "redes": {"instagram": "1"}},
                {"id": "2026-11-20-pick-tip-1448-e", "texto": "🍀 Ambos marcan en Kolding–Aalborg @1,57",
                 "solo_en": ["telegram"], "enviado": "2026-11-20T17:40"}]
        pk = [pick(texto="Ambos marcan en Kolding–Aalborg", cuota=1.57)]
        out = self.correr([{"id": "2026-11-20-pick-tip-1448", "titulo": "Pick", "estado": "verde", "cuota": 1.57, "picks": pk},
                           {"id": "2026-11-20-pick-tip-1448-e", "titulo": "Pick", "estado": "verde", "cuota": 1.57,
                            "picks": [dict(pk[0], texto="Ambos marcan · Kolding IF – Aalborg")]}], cola)
        en_tg = [k for k, v in out.items() if "telegram" in (v.get("solo_en") or ["telegram"])]
        self.assertEqual(en_tg, ["2026-11-20-pick-tip-1448"])

    def test_espera_a_que_se_confirme(self):
        out = self.correr([{"id": "2026-11-12-pick-seguro", "titulo": "Pick", "estado": "verde",
                            "cuota": 1.53, "picks": [pick(definitivo=False)]}])
        self.assertEqual(out, {})   # aún no: espera a que confirmar.py lo dé por bueno


if __name__ == "__main__":
    unittest.main()


class MismoPickDosVeces(VerdesSeguros):
    def test_mismo_pick_de_dos_canales_un_solo_verde(self):   # 14/11: Gana el Almería @1,75 y @1,83 → 3 verdes
        cola = [{"id": "2026-11-14-pick-tip-1", "texto": "🍀 Gana el Almería @1,75"},
                {"id": "2026-11-14-pick-tip-3", "texto": "🍀 Gana el Almeria @1,83"}]
        out = self.correr([
            {"id": "2026-11-14-pick-tip-1", "titulo": "Pick", "estado": "verde", "cuota": 1.75,
             "picks": [pick(texto="Gana el Almería", partido_id=7)]},
            {"id": "2026-11-14-pick-tip-3", "titulo": "Pick", "estado": "verde", "cuota": 1.83,
             "picks": [pick(texto="Gana el Almeria", partido_id=7)]},
        ], cola)
        self.assertEqual(list(out), ["2026-11-14-pick-tip-1"])
        self.assertIsNone(self.grupo)
