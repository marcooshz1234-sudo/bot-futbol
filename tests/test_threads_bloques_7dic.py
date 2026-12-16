"""07/12 (Marcos: «todo con orden, en líneas, bien separadito»): cada partido en su bloque, en mayúsculas."""
import unittest
from datetime import datetime
import threads_locas as T
from bot import MADRID

PT = {"fid": 1, "local": "Sevilla", "visitante": "Malaga", "local_en": "Sevilla", "liga": "La Liga",
      "ini": datetime(2026, 12, 7, 21, 0, tzinfo=MADRID)}


class Bloques(unittest.TestCase):
    def test_bloque(self):
        ps = [{"texto": "Más de 1,5 goles en la 2ª parte del Sevilla–Malaga", "cuota": 1.6},
              {"texto": "Malaga más de 2,5 córners", "cuota": 1.62}]
        l = T.bloques([(PT, ps), (PT, ps[:1])])
        self.assertEqual(l[0], "🇪🇸 SEVILLA – MÁLAGA · 21:00")
        self.assertEqual(l[1], "✅ Más de 1,5 goles en la 2ª parte")   # 16/12 tarde: en español, «más de»
        self.assertEqual(l[2], "✅ Málaga más de 2,5 córners")
        self.assertEqual(l[3], "")          # línea en blanco entre partidos
        self.assertNotIn("·", l[1])          # una pata por línea

    def test_nombres_cortos(self):
        self.assertEqual(T.nombre_corto("Dinamo Bucuresti"), "Dinamo")
        self.assertEqual(T.nombre_corto("União de Leiria"), "Leiria")


if __name__ == "__main__":
    unittest.main()
