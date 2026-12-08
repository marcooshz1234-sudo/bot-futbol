import unittest
import picks_datos as P


class ListonChampions(unittest.TestCase):
    """08/12: 0 de 5 en Champions. Allí el listón sube: 8/10 por equipo y 9/10 por jugador."""

    def test_champions_mas_alto(self):
        self.assertEqual(P.minimos(2), (0.80, 0.90))

    def test_resto_igual(self):
        for liga in (140, 39, 3, 848, None):
            self.assertEqual(P.minimos(liga), (P.MIN_EQUIPO, P.MIN_JUGADOR))

    def test_se_usa_en_el_filtro(self):
        src = open(P.__file__).read()
        self.assertIn("< min_eq", src)
        self.assertIn("< min_jug", src)


if __name__ == "__main__":
    unittest.main()
