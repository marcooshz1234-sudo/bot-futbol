"""29/11 (Marcos: «revisa el de mañana y probamos»): listón alto para los picks de Telegram y la escalera."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import combis_dia as C  # noqa: E402


class ListonAlto(unittest.TestCase):
    def test_dato_propio_7_de_10(self):
        self.assertTrue(C.dato_flojo({"detalle": "Celta 5/10 · Villarreal 5/10"}))
        self.assertTrue(C.dato_flojo({"detalle": "Sunderland 6/10 · Tottenham 5/10"}))
        self.assertFalse(C.dato_flojo({"detalle": "Osasuna 7/10 · Valencia 6/10"}))   # 06/12: el rival, 6/10 o más

    def test_frecuencia(self):
        self.assertTrue(C.dato_flojo({"frecuencia": 0.65}))
        self.assertFalse(C.dato_flojo({"frecuencia": 0.8}))

    def test_faltas_de_jugador(self):
        f = lambda o, d: {"mercado": "Player Fouls Committed", "opcion": o, "dato": d}
        self.assertTrue(C.dato_flojo(f("Dean Huijsen - 1", "cumple 5/6 siendo titular · 1,67 por 90'")))
        self.assertFalse(C.dato_flojo(f("X - 1", "cumple 5/6 siendo titular · 2,01 por 90'")))
        self.assertTrue(C.dato_flojo(f("Kluivert - 2", "cumple 5/6 siendo titular · 2,10 por 90'")))
        self.assertTrue(C.dato_flojo(f("X - 1", "cumple 4/6 siendo titular · 2,50 por 90'")))

    def test_se_apaga(self):
        import ajustes as AJ
        with mock.patch.object(AJ, "_control", lambda: {"liston_alto": False}):
            self.assertFalse(C.dato_flojo({"detalle": "Celta 5/10"}))

    def test_aplicado_en_telegram_y_escalera(self):
        raiz = Path(__file__).resolve().parent.parent
        self.assertEqual((raiz / "combis_dia.py").read_text(encoding="utf-8").count("not dato_flojo(p)"), 2)
        self.assertIn("(not relajado and C.dato_flojo(p))", (raiz / "escalera.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
