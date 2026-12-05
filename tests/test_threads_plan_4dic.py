"""04/12 (Marcos: «sí a todo»): Threads con menos posts y sin los formatos que menos se veían; el resumen del día
bueno también en Threads."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import redes as R  # noqa: E402
import threads_locas as T  # noqa: E402
import plantillas as PL  # noqa: E402


class PlanThreads(unittest.TestCase):
    def test_tope_diario(self):
        self.assertEqual(R.MAX_THREADS_DIA, 15)

    def test_sin_formatos_flojos(self):
        for k in T.FUERA_THREADS:
            self.assertNotIn(k, T.ROTACION)
            self.assertEqual(T.MAX_DIA[k], 0)
        self.assertTrue(PL.FUERA_ESTRELLA)

    def test_resumen_bueno_a_threads(self):
        self.assertFalse(R.resultado_sin_cuoton({"id": "2026-12-04-balance-auto", "texto": "✅ HOY: 5 de 7 EN VERDE"}))
        self.assertTrue(R.resultado_sin_cuoton({"id": "2026-12-04-balance-auto", "texto": "✅ HOY: 2 de 6 EN VERDE"}))
        self.assertTrue(R.resultado_sin_cuoton({"id": "2026-12-04-pick-seguro-verde", "verde_de": "x", "texto": "@1,50"}))


if __name__ == "__main__":
    unittest.main()


class ResumenDiaBueno(unittest.TestCase):
    def test_dia_bueno(self):
        import resumen_dia as RD
        self.assertTrue(RD.dia_bueno("HOY: 5 de 7 EN VERDE"))
        self.assertFalse(RD.dia_bueno("HOY: 2 de 6 EN VERDE"))
        self.assertFalse(RD.dia_bueno("HOY: 2 de 3 EN VERDE"))


class CupoDeTarde(unittest.TestCase):
    """05/12: a las 13:00 ya había 16 posts (9 de madrugada) y la tarde se quedaba sin cupo."""
    def test_sin_locuras_de_madrugada_y_cupo_desde_las_8(self):
        from datetime import datetime
        from bot import MADRID
        horas = [h.strftime("%H:%M") for h in T.huecos("2026-12-05", datetime(2026, 12, 5, 0, 0, tzinfo=MADRID))]
        self.assertFalse(any("01:00" <= h < "09:00" for h in horas))
        src = (Path(__file__).resolve().parent.parent / "redes.py").read_text(encoding="utf-8")
        self.assertIn('x["fecha"][11:16] >= "08:00"', src)
