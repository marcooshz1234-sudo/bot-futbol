"""10/12 (Marcos): el resumen del día del canal no dice «10 € a cada pick → +X €» (ni en el texto ni en la foto)."""
import inspect
import unittest

import resumen_dia as R


def post(i, textos, cuota, est="verde"):
    return (i, [{"texto": t} for t in textos], est, cuota)


class SinEuros(unittest.TestCase):
    def test_texto_sin_dinero(self):
        rp = [post("a", ["x"], 1.40), post("b", ["y"], 1.53), post("c", ["z"], 1.44), post("d", ["w"], 1.40, "rojo")]
        t = R.texto_corto(rp, "2026-12-10")
        self.assertIn("3 de 4", t)
        self.assertNotIn("€", t)
        self.assertNotIn("a cada pick", t)

    def test_foto_sin_caja_de_dinero(self):
        src = inspect.getsource(R.foto_resumen)
        self.assertNotIn("A CADA PICK", src)


if __name__ == "__main__":
    unittest.main()
