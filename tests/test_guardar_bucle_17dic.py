"""17/12 (Marcos: «arregla el bot»): desde el 16/12 18:00 el bucle de telegram.yml no guardaba su estado (pull/push
fallaban en silencio: -q y timeout 90) y cada tanda nueva repetía posts (el verde de la Fiorentina salió dos veces).
El guardado tiene que dejar rastro en el log y más tiempo."""
import unittest
from pathlib import Path


class GuardarBucle(unittest.TestCase):
    def test_guardado_con_rastro(self):
        y = (Path(__file__).resolve().parent.parent / ".github/workflows/telegram.yml").read_text(encoding="utf-8")
        self.assertIn('echo "GUARDAR_FALLO intento $i (código $r)"', y)
        self.assertIn("timeout 240 git push && break", y)


if __name__ == "__main__":
    unittest.main()
