import os, sys, unittest
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "backtest"))
import jugadores as J


class Jugadores(unittest.TestCase):
    """20/12: modelo de jugador de El Becario (por minutos, encogido a su posición; «actual» = lo que hace hoy el bot)."""
    def test_ritmo_encoge_y_minutos(self):
        recs = [{"min": 90, "tiros": 3, "a_puerta": 1, "faltas_c": 1}] * 10
        r = J.ritmo(recs, "tiros", 1.0)
        self.assertTrue(1.0 < r < 3.0)
        self.assertEqual(J.minutos_titular(recs), 90)
        self.assertEqual(J.minutos_titular([]), 80.0)

    def test_actual_como_el_bot(self):
        recs = [{"min": 90, "tiros": 1}] * 6 + [{"min": 90, "tiros": 0}] * 4
        self.assertAlmostEqual(J.p_actual(recs, "tiros", 1), (6 + 5 * 0.65) / 15)
        self.assertIsNone(J.p_actual(recs[:4], "tiros", 1))

    def test_prob_jugador_busca_por_nombre(self):
        recs = [{"min": 90, "tiros": 2, "a_puerta": 1, "faltas_c": 1}] * 8
        est = ({7: recs}, {1: [{"tiros": 12.0}] * 6}, J.Posiciones(), {1: {7: ("J. Pérez", "F", "2026-12-01")}})
        mismo = lambda a, b: a.split()[-1].lower() == b.split()[-1].lower()
        p = J.prob_jugador(est, 1, "h", {"tiros": (12.0, 10.0, 16)}, "Juan Pérez", "tiros", 1, mismo)
        self.assertTrue(0.7 < p < 0.95)
        self.assertIsNone(J.prob_jugador(est, 1, "h", {}, "Otro Nombre", "tiros", 1, mismo))


if __name__ == "__main__":
    unittest.main()
