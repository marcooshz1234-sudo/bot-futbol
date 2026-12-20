import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import publicar_telegram as PT


class CuotaFueraEspera(unittest.TestCase):
    """20/12: un pick aprobado no se tira para siempre porque la cuota se salga un rato del rango: espera."""
    def test_solo_cuota_espera(self):
        self.assertTrue(PT.solo_cuota_fuera("pata de más de 1,80 (@1,91)", {}))
        self.assertTrue(PT.solo_cuota_fuera("cuota 1.30 por debajo de 1.35", {}))
        self.assertTrue(PT.solo_cuota_fuera("una pata a 1.25 (mínimo 1.30 por pata)", {}))

    def test_otros_motivos_si_caducan(self):
        self.assertFalse(PT.solo_cuota_fuera("partido ya empezado", {}))
        self.assertFalse(PT.solo_cuota_fuera("pata de más de 1,80 (@1,91); mercado prohibido: Under", {}))
        self.assertFalse(PT.solo_cuota_fuera("", {}))


if __name__ == "__main__":
    unittest.main()
