"""16/12 12:28 (Marcos): listón propio de la escalera (62 % y 8 puntos) y regla final (1 pick @1,80-2,20; plan B de
2 fáciles que se acerquen a doblar; nunca @1,40-1,60 ni día sin escalera)."""
import unittest


class ListonEscalera(unittest.TestCase):
    def test_62_y_8_puntos(self):
        import escalera as E
        self.assertTrue(E.pasa_liston_escalera(0.65, 1.80))     # 65 - 55,6 = 9,4
        self.assertFalse(E.pasa_liston_escalera(0.62, 1.80))    # 62 - 55,6 = 6,4 < 8
        self.assertFalse(E.pasa_liston_escalera(0.60, 2.20))    # < 62 %
        self.assertTrue(E.pasa_liston_escalera(0.62, 2.20))     # 62 - 45,5 = 16,5

    def test_solo_escalera_no_picks(self):
        import sistema_picks as SP
        self.assertEqual(SP.LISTON, 0.75)


class PlanB(unittest.TestCase):
    def p(self, fid, cuota, prob):
        return {"partido_id": fid, "cuota": cuota, "prob": prob, "liga_id": 140}

    def test_dos_faciles_que_doblan(self):
        import escalera as E
        self.assertTrue(E.plan_b_valido([self.p(1, 1.36, 0.85), self.p(2, 1.40, 0.82)]))   # @1,90
        self.assertFalse(E.plan_b_valido([self.p(1, 1.25, 0.90), self.p(2, 1.25, 0.90)]))  # @1,56: no dobla
        self.assertFalse(E.plan_b_valido([self.p(1, 1.36, 0.70), self.p(2, 1.40, 0.82)]))  # una difícil
        self.assertFalse(E.plan_b_valido([self.p(1, 1.36, 0.85), self.p(1, 1.40, 0.82)]))  # mismo partido
        self.assertTrue(E.escalera_valida([self.p(1, 1.36, 0.85), self.p(2, 1.40, 0.82)], 1.90))

    def test_prohibido_140_160(self):
        import escalera as E
        import filtros as F
        self.assertFalse(E.escalera_valida([self.p(1, 1.50, 0.9)], 1.50))
        self.assertIsNotNone(F.calidad({"id": "2026-12-17-escalera", "cuotas": [1.55]}))
        self.assertIsNotNone(F.calidad({"id": "2026-12-17-escalera", "cuotas": [1.25, 1.25]}))
        self.assertIsNone(F.calidad({"id": "2026-12-17-escalera", "cuotas": [1.36, 1.40]}))
        self.assertIsNotNone(F.calidad({"id": "2026-12-17-escalera", "cuotas": [1.90], "prob_estimada": 0.58}))


if __name__ == "__main__":
    unittest.main()
