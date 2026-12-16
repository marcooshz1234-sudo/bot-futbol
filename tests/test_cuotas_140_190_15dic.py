"""15/12 (Marcos): sin dobles; los picks del bot, sueltos y de cuota 1,40-1,90."""
import unittest
import sistema_picks as SP


class Cuotas140a190(unittest.TestCase):
    def test_rango(self):
        self.assertEqual(SP.CUOTA, (1.40, 1.80))   # 16/12 tarde (Marcos: «bájalo a 1,80»)

    def test_menos_de_140_no_va_a_doble(self):
        # con el suelo en 1,40 ningún pick bueno queda por debajo para emparejarlo
        self.assertTrue(SP.CUOTA[0] >= SP.CUOTA_DOBLE)


if __name__ == "__main__":
    unittest.main()
