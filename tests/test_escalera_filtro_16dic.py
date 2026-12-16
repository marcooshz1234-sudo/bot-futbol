"""16/12 (Marcos): la escalera del bot pasa el mismo filtro que los picks; nada de Copa de Portugal (Lourosa @1,80)."""
import unittest
import escalera as E


class EscaleraFiltro(unittest.TestCase):
    def test_copa_portugal_fuera(self):
        sel = [{"partido_id": 1651283, "liga_id": 96, "mercado": "Double Chance", "opcion": "Draw/Away", "cuota": 1.8}]
        self.assertFalse(E.escalera_valida(sel, 1.8))

    def test_copa_italia_vale(self):
        sel = [{"partido_id": 1639883, "liga_id": 137, "cuota": 1.5}]
        self.assertTrue(E.escalera_valida(sel, 1.5))

    def test_cuota_fuera(self):
        sel = [{"partido_id": 1, "liga_id": 140, "cuota": 2.1}]
        self.assertFalse(E.escalera_valida(sel, 2.1))
        self.assertFalse(E.escalera_valida(sel, 1.3))


if __name__ == "__main__":
    unittest.main()
