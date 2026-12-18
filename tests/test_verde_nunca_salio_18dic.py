"""18/12 (Marcos: «se ha subido acertada una por la cara»): verde de una copia (Corvinul o empate) que nunca salió."""
import unittest
from unittest import mock

import verdes_auto as V


class VerdeSoloSiSalio(unittest.TestCase):
    def _leer(self, env, redes):
        def leer(ruta, defecto=None):
            r = str(ruta)
            if r.endswith("enviados.json"):
                return env
            if r.endswith("enviados_redes.json"):
                return redes
            return defecto
        return leer

    def test_sin_salir_no(self):
        with mock.patch.object(V, "leer", self._leer({}, {})):
            self.assertFalse(V._ya_salio({"id": "2026-12-18-pick-tip-2", "redes": {"threads": None}}))

    def test_salio_en_telegram_o_threads(self):
        with mock.patch.object(V, "leer", self._leer({"a": {"mensaje_id": 9}}, {"b": {"threads": "1"}})):
            self.assertTrue(V._ya_salio({"id": "a"}))
            self.assertTrue(V._ya_salio({"id": "b"}))

    def test_guarda_sin_caducada(self):
        src = open(V.RAIZ / "verdes_auto.py", encoding="utf-8").read()
        self.assertIn('if o_ is not None and not _ya_salio(o_):', src)


if __name__ == "__main__":
    unittest.main()
