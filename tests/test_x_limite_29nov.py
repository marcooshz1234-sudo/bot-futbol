"""29/11 (Marcos: «en X no se está subiendo nada»): desde el 24/11 Buffer devolvía 429 y el bucle reintentaba cada
minuto, así que el límite no se recuperaba. Además un post rechazado (hilo de más de 280) atascaba la tanda."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import x_buffer as xb  # noqa: E402

M = ZoneInfo("Europe/Madrid")
AHORA = datetime(2026, 11, 29, 12, 0, tzinfo=M)
R429 = {"errors": [{"message": 'HTTP 429: {"errors":[{"message":"Too many requests","extensions":{"code":"RATE_LIMIT"}}]}'}]}


def post(pid, fecha="2026-11-29T11:30"):
    return {"id": pid, "fecha": fecha, "texto": "🍀 algo @1,50", "redes": {"threads": "1"}}


class LimiteBuffer(unittest.TestCase):
    def correr(self, estado, posts, respuesta):
        import bot
        import incidencias
        llamadas = []

        def pedir(token, q):
            llamadas.append(q)
            return respuesta
        with tempfile.TemporaryDirectory() as d, mock.patch.object(bot, "DATOS", Path(d)), \
                mock.patch.dict(os.environ, {"BUFFER_TOKEN": "t"}), mock.patch.object(xb, "pedir", pedir), \
                mock.patch.object(incidencias, "publicaciones", lambda r: posts), \
                mock.patch("x_extra.activo", lambda c: False), mock.patch("redes.foto_threads", lambda p: None):
            (Path(d) / xb.ESTADO_F).write_text(json.dumps(dict(estado, clave=True, canal="c")))
            xb.main(AHORA)
            return json.loads((Path(d) / xb.ESTADO_F).read_text()), llamadas

    def test_429_pone_pausa_y_no_insiste(self):
        est, ll = self.correr({}, [post("2026-11-29-escalera"), post("2026-11-29-pick-seguro")], R429)
        self.assertEqual(len(ll), 1)
        self.assertGreater(est["pausa_hasta"], "2026-11-29T13:30")
        est2, ll2 = self.correr(est, [post("2026-11-29-escalera")], R429)
        self.assertEqual(ll2, [])   # en pausa: ni una llamada

    def test_rechazado_no_atasca_ni_se_reintenta(self):
        est = {"fallos": {"2026-11-29-escalera": {"cuando": "x", "error": "Invalid post: Thread item 2 exceeds the 280 character limit."}}}
        c = xb.candidatos([post("2026-11-29-escalera"), post("2026-11-29-pick-seguro")], est, {}, AHORA)
        self.assertEqual([p["id"] for p in c], ["2026-11-29-pick-seguro"])
        est["fallos"]["2026-11-29-escalera"]["error"] = R429["errors"][0]["message"]
        self.assertEqual(len(xb.candidatos([post("2026-11-29-escalera")], est, {}, AHORA)), 1)

    def test_hilo_siempre_cabe(self):
        largo = "\n".join(f"🍀 Línea número {i} con un pick bastante largo para llenar @1,{50 + i}" for i in range(20))
        for t in xb.trocear(xb.a_x(largo) + ["x" * 700]):
            self.assertLessEqual(xb.peso(t), 280)


if __name__ == "__main__":
    unittest.main()
