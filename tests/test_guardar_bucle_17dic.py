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

    def test_pull_solo_de_main(self):
        # CAUSA (17/12 02:15, reproducida): con el clon corto de actions/checkout, un «git pull» sin rama se trae TODAS
        # las ramas; al subir ramas nuevas (orden-16dic-tarde) el pull pasó a tardar más de 150 s y el bucle no guardaba.
        # Con «origin main» tarda 0,4 s. Ningún workflow puede hacer pull sin decir la rama.
        import re
        for f in (Path(__file__).resolve().parent.parent / ".github/workflows").glob("*.yml"):
            for n, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if re.search(r"git pull --rebase", l):
                    self.assertIn("origin main", l, f"{f.name}:{n}")


if __name__ == "__main__":
    unittest.main()
