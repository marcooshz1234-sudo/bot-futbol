import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
import threads_locas as TL

def pt(fid, loc, vis, liga, patas, h=20):
    return {"fid": fid, "ini": datetime(2026, 12, 16, h, 0, tzinfo=ZoneInfo("Europe/Madrid")), "local": loc, "local_en": loc,
            "visitante": vis, "visitante_en": vis, "liga": liga, "patas": patas}

def pata(m, o, prob=0.7, c=1.5):
    return {"mercado": m, "opcion": o, "prob": prob, "cuota": c, "texto": f"{m} {o}"}

class PicksMax(unittest.TestCase):
    def setUp(self):
        self._l, self._c = TL.libre, TL.cuota_bet
        TL.libre = lambda *a, **k: True
        TL.cuota_bet = lambda filas: 1.0

    def tearDown(self):
        TL.libre, TL.cuota_bet = self._l, self._c

    def test_formato(self):   # 15/12: «PICKS DE MAX», sin ✅
        ps = [pt(i, f"Local{i}", f"Visita{i}", "Serie A", [pata("Match Winner", "Home")]) for i in range(6)]
        r = TL.picks_max(ps, "s", {})
        self.assertTrue(r[2].startswith("🔥 PICKS DE COMBILOCAS | MIÉRCOLES ⚽"))
        # 16/12 tarde (Marcos, Threads norma 8): «✅1., ✅2.…» y con el partido
        self.assertIn("✅1. 🇮🇹 LOCAL0 – VISITA0: gana el Local0", r[2]); self.assertNotIn("— GANA", r[2])
        self.assertLessEqual(len(r[2]), TL.MAX_CARACTERES)

    def test_pocos_no_sale(self):
        self.assertIsNone(TL.picks_max([pt(1, "A", "B", "Serie A", [pata("Match Winner", "Home")])], "s", {}))

    def test_en_la_rotacion(self):
        self.assertIn("picks", TL.ROTACION)
        self.assertIn("picks", TL.ESPECIALES)

if __name__ == "__main__":
    unittest.main()


class SinTicksEnTodas(unittest.TestCase):
    def test_sin_ticks(self):   # 15/12: un post sí y otro no; el que no, con ➡️
        t = TL.vestir("🔥 COMBI x50 🔥\n🇪🇸 SEVILLA – MÁLAGA · 21:00\n✅ Gana el Sevilla", "a", False)
        self.assertNotIn("✅", t)
        self.assertIn("➡️ Gana el Sevilla", t)
