"""08/12 (Marcos: «que vuelva a subir como antes, un montón de cosas en Threads»): los huecos del día se rellenan
cada hora, no solo una vez por la mañana."""
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
import threads_locas as T
from bot import MADRID


class Relleno(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "auto.json").write_text("[]")
        self.p = [mock.patch.object(T, "PUB", self.tmp), mock.patch.object(T, "RELLENO", self.tmp / "r.json")]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def test_rellena_y_espera_una_hora(self):
        ahora = datetime(2026, 12, 8, 15, 30, tzinfo=MADRID)
        nuevos = [{"id": "2026-12-08-loca-th-1600-x50", "fecha": "2026-12-08T16:00", "texto": "x"}]
        with mock.patch.object(T, "posts", lambda dia, desde=None: nuevos) as _, \
                mock.patch.object(T, "guardar", lambda ps: (self.tmp / "auto.json").write_text(json.dumps(ps))):
            self.assertEqual(len(T.rellenar("2026-12-08", ahora)), 1)
            self.assertEqual(T.rellenar("2026-12-08", ahora.replace(minute=50)), [])      # antes de una hora, nada
            self.assertEqual(T.rellenar("2026-12-08", ahora.replace(hour=17)), [])        # ya están: no repite

    def test_de_noche_no(self):
        with mock.patch.object(T, "posts", side_effect=AssertionError):
            self.assertEqual(T.rellenar("2026-12-08", datetime(2026, 12, 8, 23, 0, tzinfo=MADRID)), [])


if __name__ == "__main__":
    unittest.main()
