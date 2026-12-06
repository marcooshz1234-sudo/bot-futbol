"""06/12 (Marcos): pedir perdón en el resumen de esta noche → «nota_resumen» en control.json."""
import unittest
from unittest import mock
import resumen_dia as R


class NotaResumen(unittest.TestCase):
    def test_va_en_el_resumen_de_ese_dia(self):
        rp = [({}, [{"texto": "A"}], "verde", 1.5), ({}, [{"texto": "B"}], "rojo", 1.5)]
        with mock.patch.object(R, "nota_del_dia", lambda d: "🙏 Perdón" if d == "2026-12-06" else None):
            self.assertIn("🙏 Perdón", R.texto_corto(rp, "2026-12-06"))
            self.assertNotIn("🙏 Perdón", R.texto_corto(rp, "2026-12-07"))


if __name__ == "__main__":
    unittest.main()
