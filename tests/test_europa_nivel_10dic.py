"""10/12 (Marcos): en partidos europeos los números de la liga de cada uno no valen igual. Se cuenta también cómo le
va al equipo en Europa y, según la cuota del ganador, al que la casa ve muy por debajo se le bajan sus picks de ataque
(el Plzeň con 3+ córners en Bournemouth, el Hapoel con córners contra la Juve…)."""
import unittest
import picks_datos as P


class NivelEuropa(unittest.TestCase):
    def test_debil_baja_en_ataque(self):
        mw = {"Home": 1.27, "Draw": 6.4, "Away": 11.0}
        self.assertAlmostEqual(P.ajuste_europa(0.8, "visitante", "Away Corners Over/Under", "Over 2.5", mw), 0.65)
        mw2 = {"Home": 4.2, "Draw": 3.8, "Away": 1.75}
        self.assertAlmostEqual(P.ajuste_europa(0.8, "local", "Total - Home", "Over 0.5", mw2), 0.7)

    def test_debil_no_baja_en_menos(self):
        mw = {"Home": 1.27, "Away": 11.0}
        self.assertEqual(P.ajuste_europa(0.8, "visitante", "Away Corners Over/Under", "Under 2.5", mw), 0.8)

    def test_igualado_no_cambia(self):
        mw = {"Home": 2.8, "Away": 2.5}
        self.assertEqual(P.ajuste_europa(0.8, "visitante", "Double Chance", "Draw/Away", mw), 0.8)

    def test_favoritazo_rota_en_jugadores(self):
        mw = {"Home": 1.15, "Away": 17.0}
        self.assertAlmostEqual(P.ajuste_europa(0.8, "local", "Home Player Shots", "X - 1", mw, jugador=True), 0.75)

    def test_filas_europa(self):
        hist = {7: [{"goles": [1, 0], "local": {"id": 7}, "visitante": {"id": 8}, "stats": {}, "liga": 39},
                    {"goles": [2, 1], "local": {"id": 9}, "visitante": {"id": 7}, "stats": {}, "liga": 3}]}
        self.assertEqual(len(P.filas(hist, 7)), 2)
        self.assertEqual(len(P.filas(hist, 7, europa=True)), 1)


if __name__ == "__main__":
    unittest.main()
