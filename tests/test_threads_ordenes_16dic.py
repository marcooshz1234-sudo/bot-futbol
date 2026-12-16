"""16/12 tarde · órdenes de Marcos para Threads (1-11): mismos posts, ninguno repetido, una selección en 2 posts como
mucho (contando los rellenos de cada hora), CÓRNERS DEL DÍA 2 veces, todo en español y con el rival, femeninos con
nombre completo/bandera/(FEM.), picks «✅1.» sin horas, listas sin horas, solo texto con el tema, emojis variados."""
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from zoneinfo import ZoneInfo

import threads_locas as T

MADRID = ZoneInfo("Europe/Madrid")
RAIZ = Path(__file__).resolve().parent.parent


def pt(fid, local, visitante, liga="La Liga", hora="21:00", local_en=None, visitante_en=None, patas=()):
    return {"fid": fid, "ini": datetime.fromisoformat(f"2026-12-19T{hora}").replace(tzinfo=MADRID), "local": local,
            "visitante": visitante, "local_en": local_en or local, "visitante_en": visitante_en or visitante, "liga": liga,
            "patas": list(patas)}


def pata(m, o, c=1.5, prob=0.8, texto="x", fam="goles"):
    return {"mercado": m, "opcion": o, "cuota": c, "prob": prob, "texto": texto, "familia": fam}


class Normas(unittest.TestCase):
    def test_topes(self):
        self.assertEqual(T.MAX_USOS, 2)
        self.assertEqual(T.MAX_LISTA["corners"], 2)

    def test_femenino(self):
        p = pt(1, "Roma (fem.)", "Real Madrid (fem.)", liga="UEFA Champions League Women", local_en="AS Roma W",
               visitante_en="Real Madrid W")
        with mock.patch.object(T, "_bandera", side_effect=lambda e: {"AS Roma": "🇮🇹", "Real Madrid": "🇪🇸"}.get(e, "⚽")), \
                mock.patch("combis_dia.nombre_es", side_effect=lambda n: {"AS Roma": "Roma"}.get(n, n)):
            self.assertEqual(T.nombre_partido(p), "🇮🇹 ROMA – REAL MADRID (FEM.)")
            self.assertEqual(T.cabeza(p, hora=False), "🇮🇹 ROMA – REAL MADRID (FEM.)")
            self.assertTrue(T.cabeza(p).endswith("· 21:00"))

    def test_listas_sin_hora_y_en_espaniol(self):
        partido = pt(1, "Sevilla", "Málaga")
        lin = T.bloques([(partido, [pata("Goals Over/Under", "Over 2.5", texto="Más de 2,5 goles en Sevilla – Málaga")])],
                        con_cuota=True, hora=False)
        self.assertNotRegex(lin[0], r"\d\d:\d\d")
        self.assertIn("Más de 2,5 goles", lin[1])
        self.assertNotIn("+2", lin[1])

    def test_picks_numerados_con_rival(self):
        ps = [pt(i, f"Local{i}", f"Visit{i}", hora=f"{12 + i}:00",
                 patas=[pata("Match Winner", "Home", prob=0.8, fam="gana")]) for i in range(6)]
        with mock.patch.object(T, "libre", return_value=True), mock.patch.object(T, "cuota_bet", return_value=9.0):
            r = T.picks_max(ps, "s", {})
        texto = r[2]
        filas = texto.split("\n")[2:]
        self.assertTrue(all(l.startswith(f"✅{i}. ") for i, l in enumerate(filas, 1)), filas)
        self.assertIn("LOCAL0 – VISIT0: gana el Local0", filas[0])
        self.assertNotRegex(texto, r"\d\d:\d\d")
        self.assertNotRegex(texto, r"\b(Win|BTTS|Over)\b")

    def test_relleno_cuenta_lo_de_hoy(self):
        # antes previos_de no contaba las locas del día: cada relleno de la hora empezaba de cero
        src = (RAIZ / "threads_locas.py").read_text(encoding="utf-8")
        self.assertIn("veces_, firmas_, textos_ = ya_hoy(dia, sin_locas=sin_locas)", src)
        self.assertNotIn('("-loca-th-" not in p["id"] or "-loca-th-noche-" in p["id"])', src)

    def test_partidos_frescos_y_espanioles_primero(self):
        a, b = pt(1, "Getafe", "Ajax", liga="La Liga"), pt(2, "X", "Y", liga="Eredivisie")
        with mock.patch.object(T, "_bandera", return_value="🏳️"):
            self.assertGreater(T.extra_partido(a, {}), T.extra_partido(b, {}))
            self.assertGreater(T.extra_partido(b, {}), T.extra_partido(b, {(2, "m", "o"): 1}))


class SoloTextoConTema(unittest.TestCase):
    def test_redes(self):
        import redes
        self.assertEqual(redes.TEMA_THREADS, "Apuestas deportivas")
        src = (RAIZ / "redes.py").read_text(encoding="utf-8")
        self.assertIn("foto = None   # 16/12 tarde", src)


class EnEspaniol(unittest.TestCase):
    def test_ganadores(self):
        import ganadores_win as G
        self.assertEqual(G.frase_gana("Arsenal (fem.)", {"name": "Inter W"}), "Gana el Arsenal al Inter")
        src = (RAIZ / "ganadores_win.py").read_text(encoding="utf-8")
        self.assertNotIn('- Win")', src)

    def test_combi_larga(self):
        src = (RAIZ / "combis_personales.py").read_text(encoding="utf-8")
        self.assertNotIn('"fila": f"➡️ {bandera(eq)} {nombre} — {etiqueta}"', src)

    def test_auditor(self):
        import auditar_threads as A
        mal = {"id": "2026-12-19-loca-th-1000-picks", "fecha": "2026-12-19T10:00", "solo_en": ["threads"],
               "texto": "🔥 PICKS\n\n➡️ ⭐ Inter (fem.) — Win · 21:00"}
        bien = {"id": "2026-12-19-loca-th-1020-picks", "fecha": "2026-12-19T10:20", "solo_en": ["threads"],
                "texto": "🔥 PICKS\n\n✅1. 🇮🇹 INTER – ARSENAL (FEM.): gana el Inter"}
        self.assertTrue(A.problemas_post(mal))
        self.assertEqual(A.problemas_post(bien), [])


if __name__ == "__main__":
    unittest.main()
