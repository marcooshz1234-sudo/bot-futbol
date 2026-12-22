import unittest
import publicar_telegram as P


class PausaTotalTelegram(unittest.TestCase):
    def test_no_sale_nada_ni_verdes_ni_aprobados(self):
        c = {"pausa_telegram_total": True, "aprobados": {"x": "2026-12-22T10:00"}}
        for p in ({"id": "2026-12-26-pick-claude-x"}, {"id": "2026-12-26-verde-auto-y", "verde_de": "y"},
                  {"id": "x", "ok_marcos": True}, {"id": "2026-12-26-balance-auto"}):
            self.assertTrue(P.pausa_contenido(p, c), p)

    def test_sale_lo_permitido(self):
        c = {"pausa_telegram_total": True, "permitidos_en_pausa": ["2026-12-22-aviso-parada"]}
        self.assertFalse(P.pausa_contenido({"id": "2026-12-22-aviso-parada"}, c))

    def test_sin_pausa_total_igual_que_antes(self):
        self.assertFalse(P.pausa_contenido({"id": "a", "ok_marcos": True}, {"pausa_telegram": True}))


if __name__ == "__main__":
    unittest.main()
