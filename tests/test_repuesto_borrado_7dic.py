"""07/12: el Hibernian corregido no salía porque el original (borrado por Marcos) ya había salido."""
import unittest
from unittest import mock
import comprobar_post as C

T = "🍀 Más de 2,5 goles en el partido @1,61\n\n⚽ Hibernian – Rangers · hoy 21:00"


class Repuesto(unittest.TestCase):
    def test_borrado_no_cuenta(self):
        posts = [{"id": "2026-12-07-pick-tip-3", "texto": T.replace("2,5", "2.5"), "mensaje_id": 779}]
        nuevo = {"id": "2026-12-07-pick-tip-3b", "texto": T}
        real = C.leer
        with mock.patch.object(C, "leer", side_effect=lambda r, d=None: ["2026-12-07-pick-tip-3"] if "borrados" in str(r) else real(r, d)):
            self.assertIsNone(C.mismo_pick_tg(nuevo, posts=posts))
        with mock.patch.object(C, "leer", side_effect=lambda r, d=None: [] if "borrados" in str(r) else real(r, d)):
            self.assertTrue(C.mismo_pick_tg(nuevo, posts=posts))


if __name__ == "__main__":
    unittest.main()
