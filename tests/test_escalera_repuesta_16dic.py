"""16/12: la escalera repuesta a mano (-escalera-r) cuenta como pick suelto, igual que la escalera (gol en la 1.ª parte vale)."""
import unittest
import bot


class EscaleraRepuesta(unittest.TestCase):
    def test_gol_primera_parte(self):
        p = {"id": "2026-12-16-escalera-r", "sel": ["1647901|Goals Over/Under First Half|Over 0.5"], "origen": "analista"}
        self.assertIsNone(bot.mercado_prohibido(p))
        p["id"] = "2026-12-16-escalera"
        self.assertIsNone(bot.mercado_prohibido(p))


if __name__ == "__main__":
    unittest.main()


class FotoEscaleraRepuesta(unittest.TestCase):
    def test_foto_de_marca(self):
        import publicar_telegram as PT
        for pid in ("2026-12-16-escalera", "2026-12-16-escalera-r", "2026-12-16-escalera-r2"):
            f = PT.foto_de_marca({"id": pid}, "texto corto")
            self.assertTrue(f and f.endswith("escalera.jpg"), pid)
