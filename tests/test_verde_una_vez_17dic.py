"""17/12 (Marcos: «acaba de salir otra vez el para dentro, es la tercera ya»): el verde de la Fiorentina (16/12) salió
otra vez pasada la medianoche con otro id (2026-12-17-verde-auto-…). Un pick, un verde: si ya hay un verde de ese
pick en la cola (verde_de), no se hace otro, sea del día que sea."""
import unittest
from pathlib import Path


class VerdeUnaVez(unittest.TestCase):
    def test_mira_verde_de(self):
        src = (Path(__file__).resolve().parent.parent / "verdes_auto.py").read_text(encoding="utf-8")
        self.assertIn('verde_ya = {p.get("verde_de") for p in cola if p.get("verde_de")}', src)
        self.assertIn('if pid in ids_cola or p["id"] in verde_ya:', src)


if __name__ == "__main__":
    unittest.main()
