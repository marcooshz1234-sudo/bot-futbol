import unittest
import resumen_dia as R

P = {"id": "2026-12-17-escalera", "fecha": "2026-12-17T11:36", "picks": [{"partido_id": 1, "estado": "verde"}]}


class ResumenDespuesDeLosVerdes(unittest.TestCase):
    def test_espera_verde_en_cola_sin_mensaje(self):
        cola = [{"id": "v", "verde_de": P["id"]}]
        self.assertEqual(R.verdes_sin_salir([P], "2026-12-17", cola, None, (), "23:17"), [P["id"]])

    def test_espera_verde_aun_sin_crear(self):
        self.assertEqual(R.verdes_sin_salir([P], "2026-12-17", [], None, (), "23:17"), [P["id"]])

    def test_sale_cuando_el_verde_ya_salio(self):
        cola = [{"id": "v", "verde_de": P["id"], "mensaje_id": 916}]
        self.assertEqual(R.verdes_sin_salir([P], "2026-12-17", cola, None, (), "23:17"), [])

    def test_verde_cancelado_y_rojo_no_cuentan(self):
        cola = [{"id": "v", "verde_de": P["id"]}]
        self.assertEqual(R.verdes_sin_salir([P], "2026-12-17", cola, None, {"v"}, "00:40"), [])
        rojo = dict(P, picks=[{"partido_id": 1, "estado": "rojo"}])
        self.assertEqual(R.verdes_sin_salir([rojo], "2026-12-17", [], None, (), "23:17"), [])

    def test_main_lo_usa(self):
        from pathlib import Path
        self.assertIn("verdes_sin_salir(datos.get('publicados_hoy'", Path(R.__file__).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
