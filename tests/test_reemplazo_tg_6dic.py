"""06/12 (Marcos: «y si no sale, que salga otra cosa»)."""
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import reemplazo_tg as R  # noqa: E402
from bot import MADRID  # noqa: E402

AHORA = datetime(2026, 12, 6, 19, 0, tzinfo=MADRID)


class Reemplazo(unittest.TestCase):
    def test_mete_uno_que_no_es_de_jugador(self):
        pk = {"partido_id": 9, "mercado": "Goals Over/Under", "opcion": "Over 2.5", "cuota": 1.62, "texto": "Más de 2,5 goles",
              "fecha": "2026-12-06T20:45", "local": "AC Milan", "visitante": "Parma", "competicion": "Serie A"}
        cola = []
        with mock.patch.object(R, "buscar", lambda d, a, c: pk), mock.patch("plantillas.texto_seguro", lambda p, d: "texto"):
            post = R.reemplazar({"id": "2026-12-06-pick-seguro-6"}, cola, AHORA)
        self.assertEqual(post["id"], "2026-12-06-pick-reemplazo-1")
        self.assertEqual(post["sel"], ["9|Goals Over/Under|Over 2.5"])
        self.assertEqual(cola, [post])

    def test_tope_diario(self):
        cola = [{"id": f"2026-12-06-pick-reemplazo-{i}"} for i in (1, 2, 3)]
        self.assertIsNone(R.reemplazar({"id": "x"}, cola, AHORA))

    def test_nunca_de_jugador(self):
        self.assertTrue(R.es_de_jugador({"mercado": "Away Player Shots", "opcion": "Mikel Merino - 2"}))
        self.assertFalse(R.es_de_jugador({"mercado": "Away Player Shots Total", "opcion": "Over 10.5"}))

    def test_publicador_lo_llama(self):
        src = (Path(__file__).resolve().parent.parent / "publicar_telegram.py").read_text(encoding="utf-8")
        self.assertIn("reemplazo_tg.reemplazar(p, cola, ahora)", src)


if __name__ == "__main__":
    unittest.main()
