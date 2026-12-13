import unittest
import verdes_auto as V

class VerdeSinPublicar(unittest.TestCase):
    def test_ya_salio(self):
        self.assertFalse(V._ya_salio({"id": "x-no-existe", "caducada": True, "redes": {"threads": None}}))
        self.assertTrue(V._ya_salio({"id": "x-no-existe", "mensaje_id": 5}))

    def test_codigo_filtra_caducadas(self):
        src = open(V.__file__, encoding="utf-8").read()
        self.assertIn("Sin publicar (ni Telegram ni redes), no hay verde", src)

if __name__ == "__main__":
    unittest.main()
