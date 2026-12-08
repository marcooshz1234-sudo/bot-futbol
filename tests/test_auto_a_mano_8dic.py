"""08/12: la recogida borró de auto.json los picks puestos a mano (Sabah, Read, Sporting, combi de tiros)."""
import unittest
import plantillas as P


class AMano(unittest.TestCase):
    def test_a_mano(self):
        self.assertTrue(P.a_mano({"id": "2026-12-08-pick-extra-sabah", "origen": "claude", "directo": True}))
        self.assertTrue(P.a_mano({"id": "x", "nota": "Marcos: mételo"}))
        self.assertTrue(P.a_mano({"id": "x", "fijo": True}))
        self.assertFalse(P.a_mano({"id": "2026-12-08-pick-seguro-3", "origen": "analista", "directo": True}))


if __name__ == "__main__":
    unittest.main()
