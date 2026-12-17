"""17/12 (Marcos deja preparados los posts de vie-dom para aprobarlos con ✅): con la pausa de Telegram, lo que Marcos
aprueba con ✅ (control.json «aprobados») también sale, no solo lo marcado ok_marcos."""
import unittest

import publicar_telegram as PT


class PausaAprobados(unittest.TestCase):
    def test(self):
        p = {"id": "2026-12-19-pick-claude-x"}
        self.assertTrue(PT.pausa_contenido(p, {"pausa_telegram": True}))
        self.assertFalse(PT.pausa_contenido(p, {"pausa_telegram": True, "aprobados": {"2026-12-19-pick-claude-x": "2026-12-19T10:00"}}))


if __name__ == "__main__":
    unittest.main()
