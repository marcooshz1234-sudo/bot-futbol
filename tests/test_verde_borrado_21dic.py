"""21/12: Marcos borró la escalera del Villa del canal; lo borrado no se celebra con un verde."""
import unittest
from unittest import mock

import verdes_auto as V


class VerdeNoBorrado(unittest.TestCase):
    def test_borrados_ids(self):
        with mock.patch.object(V, "leer", lambda ruta, defecto=None: ["2026-12-21-escalera-r1"] if str(ruta).endswith("borrados.json") else defecto):
            self.assertIn("2026-12-21-escalera-r1", V.borrados_ids())

    def test_guarda_en_main(self):
        src = open(V.RAIZ / "verdes_auto.py", encoding="utf-8").read()
        self.assertIn('if p["id"] in borrados_ids():', src)


if __name__ == "__main__":
    unittest.main()
