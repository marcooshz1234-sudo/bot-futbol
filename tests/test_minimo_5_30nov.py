"""30/11 (Marcos: «mínimo siempre 5 picks al día… aunque haya solo 2 partidos»): nivel 3 de rescate."""
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import combis_dia as C  # noqa: E402

M = ZoneInfo("Europe/Madrid")


def pk(pid, m, o, cuota=1.5, prob=0.7, detalle="Equipo 8/10 · Rival 7/10", fecha="2026-12-01T21:00"):
    return {"partido_id": pid, "mercado": m, "opcion": o, "cuota": cuota, "prob_aprendida": prob, "detalle": detalle,
            "fecha": fecha, "texto": f"{m} {o}", "local": "A", "visitante": "B"}


class Rescate(unittest.TestCase):
    def setUp(self):
        self.p1 = mock.patch.object(C, "pool_rachas", lambda d: [])
        self.p2 = mock.patch.object(C, "pool_crudo", lambda d: [])
        self.p1.start(); self.p2.start()

    def tearDown(self):
        self.p1.stop(); self.p2.stop()

    def r(self, pools, hechos):
        return C.pick_extra(pools, "2026-12-01", (15, 0), hechos, ya=[], usados=[], relajado=3)

    def test_segundo_del_mismo_partido_si_es_de_otro_tipo(self):
        gana = pk(1, "Match Winner", "Home")
        corners = pk(1, "Corners Over Under", "Over 8.5")
        self.assertEqual(self.r([[corners]], [gana])[0]["mercado"], "Corners Over Under")

    def test_nunca_dos_de_goles_ni_tres_del_mismo(self):
        gana = pk(1, "Match Winner", "Home")
        self.assertIsNone(self.r([[pk(1, "Total - Home", "Over 1.5")]], [gana]))
        tiros = pk(1, "Shots.1x2", "Home")
        self.assertIsNone(self.r([[pk(1, "Corners Over Under", "Over 8.5")]], [gana, tiros]))

    def test_nunca_tarjetas_ni_dato_muy_flojo_ni_poco_valor(self):
        self.assertIsNone(self.r([[pk(2, "Cards Over Under", "Over 3.5")]], []))
        self.assertIsNone(self.r([[pk(2, "Match Winner", "Home", detalle="Equipo 5/10")]], []))
        self.assertIsNone(self.r([[pk(2, "Match Winner", "Home", prob=0.5, cuota=1.5)]], []))
        self.assertIsNone(self.r([[pk(2, "Match Winner", "Home", cuota=1.30)]], []))

    def test_bucle_usa_el_rescate_hasta_5(self):
        src = (Path(__file__).resolve().parent.parent / "combis_dia.py").read_text(encoding="utf-8")
        self.assertIn('if not r and len(hechos) < EXTRA_PICKS["minimo_duro"]:', src)
        self.assertEqual(C.EXTRA_PICKS["minimo_duro"], 5)


class Rachas(unittest.TestCase):
    def test_racha_de_jugador_y_de_equipo(self):
        self.assertTrue(C.RACHA_JUG.search("cumple 5/6 siendo titular · 2,82 por 90' (3-2)"))
        self.assertTrue(C.RACHA_EQ.search("ha superado la línea en 8 de sus últimos 8 (1-2)"))

    def test_texto_usa_los_motivos_fijos(self):
        src = (Path(__file__).resolve().parent.parent / "plantillas.py").read_text(encoding="utf-8")
        self.assertIn('if p.get("motivos_fijos"):', src)


if __name__ == "__main__":
    unittest.main()


class RescateGrandes(unittest.TestCase):
    """02/12: el rescate cogió «Mallorca gana alguna parte» (Copa) en un día de grandes y al publicar cayó."""
    def test_pools_del_rescate_respetan_liga_permitida(self):
        src = (Path(__file__).resolve().parent.parent / "combis_dia.py").read_text(encoding="utf-8")
        cuerpo_crudo = src.split("def pool_crudo(dia):")[1].split("\ndef ")[0]
        cuerpo_rachas = src.split("def pool_rachas(dia):")[1].split("\ndef ")[0]
        self.assertIn("liga_permitida", cuerpo_crudo)
        self.assertIn("liga_permitida", cuerpo_rachas)


class RescateSinRaros(unittest.TestCase):
    """04/12: Farul–FCSB (Liga I) salió del rescate dos veces y cayó al publicar por «partido raro»."""
    def test_rescate_filtra_ligas_raras(self):
        src = (Path(__file__).resolve().parent.parent / "combis_dia.py").read_text(encoding="utf-8")
        cuerpo = src.split("def _rescate(")[1].split("\\ndef ")[0]
        self.assertIn("liga_conocida(", cuerpo)
