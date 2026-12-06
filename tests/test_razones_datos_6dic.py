"""06/12 (Marcos: «nada de "este equipo está entre el 1 y el 20"… picks buenos explicados con datos»)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import razones as R  # noqa: E402
import combis_dia as C  # noqa: E402


def partido(loc, gf, gc):
    return {"goles_90": [gf, gc], "estado": "FT", "local": {"id": loc}}


class RazonesConDatos(unittest.TestCase):
    def setUp(self):
        # el 1 (local) marca en 8 de 10; el 2 encaja en 9 de 10
        self.hist = {1: [partido(1, 1 if i < 8 else 0, 1) for i in range(10)],
                     2: [partido(2, 0, 1 if i < 9 else 0) for i in range(10)]}

    def test_equipo_marca(self):
        l = R.lineas_mercado({"mercado": "Total - Home", "opcion": "Over 0.5"}, self.hist, 1, 2, "Cádiz", "Burgos")
        self.assertEqual(l, ["El Cádiz ha marcado en 8 de sus últimos 10.", "El Burgos ha encajado en 9 de sus últimos 10."])

    def test_goles_del_partido(self):
        l = R.lineas_mercado({"mercado": "Goals Over/Under", "opcion": "Over 1.5"}, self.hist, 1, 2, "A", "B")
        self.assertTrue(l[0].startswith("Más de 1,5 goles en"))

    def test_sin_puestos_de_la_tabla(self):
        src = (Path(__file__).resolve().parent.parent / "razones.py").read_text(encoding="utf-8")
        self.assertNotIn('va {pa_}º y el {abajo} {pb_}º', src)
        self.assertIn('re.search(r"\\d+º", f)', src)

    def test_listón_pide_rival(self):
        self.assertTrue(C.dato_flojo({"detalle": "Cádiz 8/10 · Burgos 5/10"}))
        self.assertFalse(C.dato_flojo({"detalle": "Cádiz 8/10 · Burgos 8/10"}))


if __name__ == "__main__":
    unittest.main()
