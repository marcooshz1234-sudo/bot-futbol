"""01/12: el resumen no salió porque esperaba a «Gana el Barcelona» (2026-12-02-pick-tip-2), un pick de MAÑANA
publicado hoy a las 21:29. Los picks de días siguientes no cuentan ni se esperan."""
import unittest
import resumen_dia as R


def post(pid, fecha, estado="pendiente"):
    return {"id": pid, "fecha": fecha, "texto": "🍀 Gana el Barcelona @1,38", "titulo": "Gana el Barcelona",
            "picks": [{"texto": "Gana el Barcelona", "cuota": 1.38, "partido_id": 1570555, "estado": estado}]}


class PickDeManana(unittest.TestCase):
    def test_no_espera_al_de_manana(self):
        self.assertEqual(R.sin_resolver([post("2026-12-02-pick-tip-2", "2026-12-01T21:29")], "2026-12-01"), 0)
        self.assertEqual(R.sin_resolver([post("2026-12-01-pick-seguro", "2026-12-01T10:30")], "2026-12-01"), 1)

    def test_no_entra_en_el_resumen_de_hoy(self):
        picks, _ = R.picks_dia([post("2026-12-02-pick-tip-2", "2026-12-01T21:29", "verde")], "2026-12-01")
        self.assertEqual(picks, [])


class TextoLineaEquipo(unittest.TestCase):
    def test_linea_de_remates_del_equipo(self):
        import picks as P
        self.assertEqual(P.texto_pick("Away Player Shots Total", "Over 6.5", "Inter", "Genoa"), "Genoa: más de 6,5 remates")
        self.assertEqual(P.texto_pick("Away Player Shots", "Leif Davis - 1", "A", "B"), "Leif Davis: 1+ tiros")


if __name__ == "__main__":
    unittest.main()
