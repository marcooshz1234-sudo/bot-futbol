import unittest
import hoy_telegram as H

class HoyTelegram(unittest.TestCase):
    def test_no_cuenta_verdes_ni_resumenes(self):   # 15/12: contar solo picks (también copias de tipsters)
        for k in ("2026-12-15-verde-auto-x", "2026-12-15-balance-auto", "2026-12-15-escalera-por-un-gol"):
            self.assertTrue(any(n in k for n in H.NO_CUENTA))
        self.assertFalse(any(n in "2026-12-15-pick-tip-1" for n in H.NO_CUENTA))
        self.assertFalse(any(n in "2026-12-15-escalera" for n in H.NO_CUENTA))

if __name__ == "__main__":
    unittest.main()


class CopiasFiltro(unittest.TestCase):
    def test_malaga_no_sale_sola(self):   # 15/12: el Málaga @1,91 salió solo y falló
        import copiar_tipsters as C
        r = C.filtro_copia({"partido_id": 1, "mercado": "Total - Away", "opcion": "Over 1.5", "cuota": 1.91, "texto": "x"})
        self.assertTrue(r.get("requiere_ok"))
        self.assertIn("NO pasa nuestro filtro", r["aviso"])
