import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import publicar_telegram as PT


class PlanB(unittest.TestCase):
    """21/12: dos jugadores por prioridad; sale el 2.º solo si el 1.º no sale."""
    cola = lambda self, **k: [dict({"id": "uno"}, **k)]

    def test_espera_mientras_la_1_no_se_decide(self):
        self.assertEqual(PT.plan_b({"id": "dos", "solo_si_no_sale": "uno"}, self.cola()), "espera")

    def test_si_sale_la_1_caduca(self):
        self.assertEqual(PT.plan_b({"id": "dos", "solo_si_no_sale": "uno"}, self.cola(mensaje_id=5)), "caduca")

    def test_si_la_1_no_es_titular_sigue(self):
        self.assertIsNone(PT.plan_b({"id": "dos", "solo_si_no_sale": "uno"}, self.cola(caducada="no es titular")))

    def test_sin_plan_b(self):
        self.assertIsNone(PT.plan_b({"id": "x"}, self.cola()))


if __name__ == "__main__":
    unittest.main()
