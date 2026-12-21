import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import publicar_telegram as PT


class OkMarcosLigas(unittest.TestCase):
    """21/12: el OK de Marcos manda sobre «fuera de las 5 grandes» (Gana el Porto se tiró)."""
    def test_ok(self):
        self.assertTrue(PT.ok_de_marcos({"id": "x", "ok_marcos": True}, {}))
        self.assertTrue(PT.ok_de_marcos({"id": "x"}, {"aprobados": {"x": "2026-12-21T21:00"}}))
        self.assertFalse(PT.ok_de_marcos({"id": "x"}, {}))

    def test_guarda_en_el_bucle(self):
        src = open(os.path.join(os.path.dirname(PT.__file__), "publicar_telegram.py"), encoding="utf-8").read()
        self.assertIn("fuera_de_grandes(p, p[\"fecha\"][:10]) and not ok_de_marcos(p, control)", src)


if __name__ == "__main__":
    unittest.main()
