import unittest
import redes

class FotoConOtroNombre(unittest.TestCase):
    def test_usa_la_foto_del_post(self):
        p = {"id": "no-existe-este-id", "foto": "publicaciones/media/2026-12-13-semanal-redes.jpg", "texto": "x"}
        u = redes.url_media(p, "jpg")
        self.assertTrue(u and "2026-12-13-semanal-redes.jpg" in u)

    def test_sin_foto_none(self):
        self.assertIsNone(redes.url_media({"id": "no-existe-este-id", "texto": "x"}, "jpg"))

if __name__ == "__main__":
    unittest.main()
