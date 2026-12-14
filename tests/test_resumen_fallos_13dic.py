import unittest
import resumen_dia as R

class ResumenFallos(unittest.TestCase):
    def test_corto_no_corta_dos_partes(self):
        self.assertEqual(R._corto("Real Madrid marca en las dos partes", "Real Madrid – Osasuna"),
                         "Real Madrid marca en las dos partes")
        self.assertEqual(R._corto("Gol en la 1.ª parte en Mainz–Freiburg", "x"), "Gol en la 1.ª parte")

    def test_cuota_total_de_la_doble(self):
        cola = [{"id": "a", "texto": "Doble\n➡️ Palace marca @1,22\n➡️ Milan marca @1,30\n🍀 Cuota total @1,59"}]
        self.assertEqual(R._cuota_post("a", cola), 1.59)

    def test_bonito(self):
        self.assertEqual(R.bonito("Cesar Tarrega · Atletico Madrid"), "César Tárrega · Atlético Madrid")

if __name__ == "__main__":
    unittest.main()


class CortoPrimeraParte(unittest.TestCase):
    def test_no_se_queda_en_gol(self):   # 14/12: la foto del lunes ponía «GOL» y «GOL + MÁS DE 1,5 GOLES»
        self.assertEqual(R._corto("Gol en la 1ª parte del Atalanta–Genoa", "x"), "Gol en la 1ª parte")
        self.assertEqual(R._corto("Más de 1,5 goles en Hull City–Tottenham", "x"), "Más de 1,5 goles")


class ResumenIncompleto(unittest.TestCase):
    def test_espera(self):   # 14/12: salió «3 de 3» con la doble en «comprobando»
        import comprobar_post as C
        src = open("publicar_telegram.py", encoding="utf-8").read()
        self.assertIn("resumen_incompleto(p", src)
        self.assertIsNone(C.resumen_incompleto({"id": "2026-12-14-pick-x", "texto": "1 de 1"}))
