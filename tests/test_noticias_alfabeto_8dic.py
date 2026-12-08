"""08/12: un titular de 懂球帝 salió como argumento del Man. United–Leipzig."""
import unittest
from unittest import mock
import noticias as N


class Alfabeto(unittest.TestCase):
    def test_fuera_chino(self):
        ns = {"1": [{"titulo": "Cunha: las protestas de la afición del United son comunes", "fuente": "懂球帝",
                     "tipos": ["crisis"], "equipo": "RB Leipzig"},
                    {"titulo": "Crisis en el Leipzig tras perder el derbi", "fuente": "AS", "tipos": ["crisis"],
                     "equipo": "RB Leipzig"}]}
        with mock.patch.object(N, "leer", lambda *a, **k: ns), mock.patch.object(N, "FUTBOL", r"."):
            r = N.razones(1)
        self.assertTrue(all("懂球帝" not in x[1] for x in r))
        self.assertTrue(any("(AS)" in x[1] for x in r))


if __name__ == "__main__":
    unittest.main()
