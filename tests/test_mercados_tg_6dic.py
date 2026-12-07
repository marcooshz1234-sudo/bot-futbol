"""06/12 (Marcos «hazlo»): fuera de los sueltos de Telegram y la escalera los mercados que perdían."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import combis_dia as C  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


class MercadosTelegram(unittest.TestCase):
    def test_fuera(self):
        for m, o in [("Goals Over/Under - Second Half", "Over 1.5"), ("Both Teams Score", "Yes"),
                     ("To Score In Both Halves By Teams", "Home")]:
            self.assertTrue(C.mercado_flojo_tg({"mercado": m, "opcion": o}), m)

    def test_dentro(self):
        for m, o in [("Away Player Shots", "David Hancko - 1"), ("Total - Away", "Over 0.5"), ("Match Winner", "Home"), ("Double Chance", "Home/Draw"),
                     ("Goals Over/Under", "Over 2.5"), ("Away Player Shots Total", "Over 6.5"), ("Shots.1x2", "Home")]:
            self.assertFalse(C.mercado_flojo_tg({"mercado": m, "opcion": o}), m)

    def test_aplicado(self):
        self.assertEqual((RAIZ / "combis_dia.py").read_text(encoding="utf-8").count("mercado_flojo_tg(p)"), 4)
        self.assertIn("C.mercado_flojo_tg(p)", (RAIZ / "escalera.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()


# 07/12: estos tests no miran el registro real de familias (familias.py), que cambia cada día
from unittest import mock as _mock
import familias as _familias
_p = _mock.patch.object(_familias, "tabla", lambda: {})


def setUpModule():
    _p.start()


def tearDownModule():
    _p.stop()
