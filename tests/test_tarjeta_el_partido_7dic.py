"""07/12 (Marcos: copia Hibernian–Rangers con «EL PARTIDO» en la foto y «2.5» con punto)."""
import unittest
import tarjeta_tg as T
import copiar_tipsters as C


class ElPartido(unittest.TestCase):
    def test_no_sale_el_partido(self):
        f = T.filas(["Más de 2.5 goles en el partido"], "Hibernian – Rangers")[0]
        self.assertEqual(f["nombre"], "Partido")
        self.assertEqual(f["pick"], "+2,5 GOLES")

    def test_coma_en_la_copia(self):
        self.assertEqual(C.limpiar("Más de 2.5 goles en el partido"), "Más de 2,5 goles en el partido")


if __name__ == "__main__":
    unittest.main()
