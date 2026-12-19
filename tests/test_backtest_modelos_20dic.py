import os, sys, unittest
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "backtest"))
import modelos as M


class Distribuciones(unittest.TestCase):
    """20/12: las piezas del backtest suman 1 y dan lo que deben (si no, las comparaciones no valen)."""
    def test_poisson_y_nb(self):
        self.assertAlmostEqual(sum(M.pois_pmf(1.4, 30)), 1, places=6)
        nb = M.nb_pmf(5, 8, 80)
        self.assertAlmostEqual(sum(nb), 1, places=5)
        self.assertAlmostEqual(sum(i * x for i, x in enumerate(nb)), 5, places=3)
        self.assertAlmostEqual(sum((i - 5) ** 2 * x for i, x in enumerate(nb)), 5 + 25 / 8, places=2)

    def test_mayor_y_matriz(self):
        a, b = M.pois_pmf(1.5, 40), M.pois_pmf(1.0, 40)
        emp = sum(x * y for x, y in zip(a, b))
        self.assertAlmostEqual(M.mayor(a, b) + M.mayor(b, a) + emp, 1, places=6)
        P = M.mercados_goles(M.matriz_goles(1.5, 1.1, -0.1))
        self.assertAlmostEqual(P["1"] + P["X"] + P["2"], 1, places=6)
        self.assertGreater(P["1"], P["2"])

    def test_actual_es_el_peor_lado(self):
        r = lambda gf: {"casa": True, "gf": gf, "gc": 0}
        h, a = [r(1)] * 10, [r(0)] * 5 + [r(1)] * 5
        f = lambda x: x["gf"] > 0
        self.assertAlmostEqual(M.p_actual(h, a, f, f), (5 + 1.3) / 12)


if __name__ == "__main__":
    unittest.main()
