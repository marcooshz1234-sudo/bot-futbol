"""18/12 (Marcos: «sí»): la escalera del Bayern, cancelada y luego aprobada, se quedaba con «caducada: cancelado»."""
import unittest

import publicar_telegram as P


class Descancelar(unittest.TestCase):
    def test_vuelve_si_ya_no_esta_cancelada(self):
        p = {"id": "2026-12-18-escalera-r1", "caducada": "cancelado"}
        self.assertTrue(P.descancelar(p, {"cancelados": []}))
        self.assertNotIn("caducada", p)

    def test_sigue_cancelada(self):
        p = {"id": "x", "caducada": "cancelado"}
        self.assertFalse(P.descancelar(p, {"cancelados": ["x"]}))
        self.assertEqual(p["caducada"], "cancelado")

    def test_otros_motivos_y_enviados_no(self):
        self.assertFalse(P.descancelar({"id": "y", "caducada": "no es titular"}, {}))
        self.assertFalse(P.descancelar({"id": "z", "caducada": "cancelado", "mensaje_id": 5}, {}))


if __name__ == "__main__":
    unittest.main()
