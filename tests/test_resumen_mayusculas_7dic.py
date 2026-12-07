"""07/12: el «6 DE 7 EN VERDE» de Threads (pedido por Marcos) no salía: el «de» en mayúsculas no se reconocía."""
import unittest
import redes


class Mayusculas(unittest.TestCase):
    def test_6_de_7_en_mayusculas_va_a_threads(self):
        p = {"id": "2026-12-07-resumen-threads", "texto": "🔥 6 DE 7 EN VERDE HOY EN TELEGRAM 🔥"}
        self.assertFalse(redes.resultado_sin_cuoton(p))

    def test_dia_flojo_no(self):
        p = {"id": "2026-12-07-resumen-threads", "texto": "2 DE 7 en verde"}
        self.assertTrue(redes.resultado_sin_cuoton(p))


if __name__ == "__main__":
    unittest.main()
