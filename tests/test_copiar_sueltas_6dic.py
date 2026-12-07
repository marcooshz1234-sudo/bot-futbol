"""06/12 (Marcos): las sueltas de los canales buenos salen solas en Telegram aunque el bot no pueda seguirlas."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import copiar_tipsters as CT  # noqa: E402


class CopiarSueltas(unittest.TestCase):
    def test_suelta_de_canal_bueno_sale(self):
        with mock.patch.object(CT, "acierto_tipster", lambda n: 0.8):
            # 07/12 23:19 (Marcos): sin partido en los datos del bot, siempre su botón, aunque el canal sea bueno
            self.assertIn("requiere_ok", CT.sin_seguir({"tipster": "INSIDER", "texto": "Ambos marcan"}))
            self.assertEqual(CT.sin_seguir({"tipster": "INSIDER", "texto": "Ambos marcan", "partido_id": 1}), {})

    def test_favoritos_salen(self):
        with mock.patch.object(CT, "acierto_tipster", lambda n: 0.6):
            for t in ("Tipster Pérez", "TipsAnalistas", "PABLO ANALISTA"):
                self.assertIn("requiere_ok", CT.sin_seguir({"tipster": t, "texto": "Más de 2.5 goles"}))

    def test_crear_apuesta_y_canal_flojo_esperan(self):
        with mock.patch.object(CT, "acierto_tipster", lambda n: 0.8):
            self.assertIn("requiere_ok", CT.sin_seguir({"tipster": "INSIDER", "texto": "Crear apuesta: gana A + over"}))
        with mock.patch.object(CT, "acierto_tipster", lambda n: 0.4):
            self.assertIn("requiere_ok", CT.sin_seguir({"tipster": "MERIDIANPICKS", "texto": "Ambos marcan"}))


if __name__ == "__main__":
    unittest.main()
