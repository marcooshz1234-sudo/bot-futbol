"""06/12 (Marcos): los picks de jugador solo salen cuando se sabe la alineación y el jugador es titular."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alineacion_tg as A  # noqa: E402
from bot import MADRID  # noqa: E402

INI = datetime(2026, 12, 6, 21, 0, tzinfo=MADRID)
P = {"id": "x", "sel": ["1|Away Player Shots|David Hancko - 1"]}


class FakeAPI:
    def __init__(self, xi):
        self.xi, self.n = xi, 0

    def get(self, ruta, **k):
        self.n += 1
        return [{"startXI": [{"player": {"name": n}} for n in self.xi[:11]]},
                {"startXI": [{"player": {"name": n}} for n in self.xi[11:]]}] if self.xi else []


class AlineacionTG(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p1 = mock.patch.object(A, "CACHE", Path(self.d.name) / "c.json")
        self.p2 = mock.patch.object(A, "inicio", lambda fid: INI)
        self.p1.start(); self.p2.start()

    def tearDown(self):
        self.p1.stop(); self.p2.stop(); self.d.cleanup()

    def test_no_es_de_jugador(self):
        self.assertIsNone(A.estado({"sel": ["1|Total - Away|Over 0.5"]}, INI))

    def test_espera_hasta_70_min_antes(self):
        self.assertEqual(A.estado(P, INI - timedelta(hours=3))[0], "espera")

    def test_titular_sale(self):
        xi = ["D. Hancko"] + [f"J{i}" for i in range(21)]
        self.assertEqual(A.estado(P, INI - timedelta(minutes=50), FakeAPI(xi)), ("sale", None))

    def test_no_titular_no_sale(self):
        xi = [f"J{i}" for i in range(22)]
        self.assertEqual(A.estado(P, INI - timedelta(minutes=50), FakeAPI(xi)), ("no", "no es titular"))

    def test_sin_alineacion_espera_y_luego_no(self):
        self.assertEqual(A.estado(P, INI - timedelta(minutes=50), FakeAPI([]))[0], "espera")
        self.assertEqual(A.estado(P, INI - timedelta(minutes=5), FakeAPI([])), ("no", "sin alineación a tiempo"))

    def test_publicador_lo_usa(self):
        src = (Path(__file__).resolve().parent.parent / "publicar_telegram.py").read_text(encoding="utf-8")
        self.assertIn("alineacion_tg.estado(p, ahora)", src)


if __name__ == "__main__":
    unittest.main()


class FalloCerrado(unittest.TestCase):
    """06/12: con un error al mirar la alineación, el Merino salió igual. Ahora no sale."""
    def test_api_con_clave_y_fallo_cerrado(self):
        src = (Path(__file__).resolve().parent.parent / "alineacion_tg.py").read_text(encoding="utf-8")
        self.assertIn('API(os.environ["API_FOOTBALL_KEY"])', src)
        pt = (Path(__file__).resolve().parent.parent / "publicar_telegram.py").read_text(encoding="utf-8")
        # 16/12 tarde: igual, salvo en la vista previa para Marcos (no sale: solo se le enseña)
        self.assertIn('al = ("espera", None) if _A.es_de_jugador(p) and not previa else None', pt)
