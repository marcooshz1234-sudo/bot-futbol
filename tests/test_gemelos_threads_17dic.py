"""17/12 (Marcos): cada verde de Telegram va también a Threads con la misma foto (tarjeta «PICK ACERTADO») y el enlace."""
import unittest
from pathlib import Path
from datetime import datetime

import verdes_auto as V


class Gemelos(unittest.TestCase):
    def test(self):
        v = {"id": "2026-12-17-verde-auto-x", "resultado": "verde", "solo_en": ["telegram"], "mensaje_id": 910,
             "enviado": "2026-12-17T21:10", "foto": "publicaciones/media/x.tarjeta.jpg", "verde_de": "x",
             "texto": "PARA DENTRO SEÑORES ✅🤑\n\n✅ El Sporting saca 4 o más córners\n\n📈 Cuota @1,44\n\nSeguimos"}
        viejo = dict(v, id="2026-12-16-verde-auto-y", enviado="2026-12-16T22:00")
        cola = [v, viejo]
        n = V.gemelos_threads(cola, datetime(2026, 12, 17, 21, 15))
        self.assertEqual([g["id"] for g in n], ["2026-12-17-verde-auto-x-th"])
        g = n[0]
        self.assertEqual(g["solo_en"], ["threads"])
        self.assertEqual(g["foto"], v["foto"])
        self.assertIn("✅ El Sporting saca 4 o más córners @1,44 ✔️", g["texto"])
        self.assertIn("t.me/tipscombilocas", g["texto"])
        self.assertLessEqual(len(g["texto"]), 500)
        self.assertEqual(V.gemelos_threads(cola, datetime(2026, 12, 17, 21, 20)), [])   # una vez
        self.assertNotIn("verde_de", g)   # no cuenta como verde de Telegram (un pick, un verde)

    def test_tambien_sin_verdes_nuevos(self):
        src = (Path(V.__file__)).read_text(encoding="utf-8")
        i = src.index("    if not nuevos:\n        # 17/12")
        self.assertIn("gemelos_threads(cola, ahora)", src[i:i + 300])

    def test_redes_lo_deja_salir_en_threads_con_foto(self):
        import redes as R
        g = {"id": "2026-12-17-verde-auto-x-th", "resultado": "verde", "de_telegram": "x", "texto": "✅ a @1,44",
             "solo_en": ["threads"], "foto_en_threads": True}
        self.assertFalse(R.resultado_sin_cuoton(g))
        self.assertFalse(R.pick_suelto(g))
        sin = dict(g); sin.pop("de_telegram")
        self.assertTrue(R.resultado_sin_cuoton(sin))   # los demás verdes siguen sin ir a Threads


if __name__ == "__main__":
    unittest.main()
