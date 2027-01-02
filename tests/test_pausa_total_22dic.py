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

    def test_verde_de_lo_permitido_sale_solo(self):
        c = {"pausa_telegram_total": True, "permitidos_en_pausa": ["2027-01-02-escalera"]}
        self.assertFalse(P.pausa_contenido({"id": "2027-01-02-verde-auto-2027-01-02-escalera",
                                            "verde_de": "2027-01-02-escalera"}, c))
        self.assertTrue(P.pausa_contenido({"id": "2027-01-02-verde-auto-otro", "verde_de": "2027-01-02-otro"}, c))

    def test_sin_pausa_total_igual_que_antes(self):
        self.assertFalse(P.pausa_contenido({"id": "a", "ok_marcos": True}, {"pausa_telegram": True}))

    def test_ningun_script_envia_al_canal(self):
        import os
        from unittest.mock import patch
        with patch.dict(os.environ, {"TELEGRAM_CANAL": "-100123"}), patch.object(P, "canal_en_pausa_total", return_value=True):
            P.PERMITIR_CANAL = False
            self.assertTrue(P.bloqueo_canal("sendPhoto", {"chat_id": "-100123"}))   # buenos días de marca_tg
            self.assertTrue(P.bloqueo_canal("sendMessage", {"chat_id": -100123}))
            self.assertFalse(P.bloqueo_canal("sendMessage", {"chat_id": "555"}))     # avisos privados a Marcos sí
            self.assertFalse(P.bloqueo_canal("editMessageText", {"chat_id": "-100123"}))
            with self.assertRaises(RuntimeError):
                P.api("x", "sendPhoto", {"chat_id": "-100123"})
            P.PERMITIR_CANAL = True
            self.assertFalse(P.bloqueo_canal("sendPhoto", {"chat_id": "-100123"}))
            P.PERMITIR_CANAL = False
        with patch.dict(os.environ, {"TELEGRAM_CANAL": "-100123"}), patch.object(P, "canal_en_pausa_total", return_value=False):
            self.assertFalse(P.bloqueo_canal("sendPhoto", {"chat_id": "-100123"}))


if __name__ == "__main__":
    unittest.main()
