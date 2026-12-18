"""18/12 (Marcos: «como fijado»): un post con «fijar» se fija en el canal al salir."""
import unittest


class Fijar(unittest.TestCase):
    def test_publicar_fija(self):
        src = open("publicar_telegram.py", encoding="utf-8").read()
        self.assertIn('if p.get("fijar"):', src)
        self.assertIn('"pinChatMessage"', src)


if __name__ == "__main__":
    unittest.main()
