import unittest
import hoy_telegram as H

class HoyTelegram(unittest.TestCase):
    def test_no_cuenta_verdes_ni_resumenes(self):   # 15/12: contar solo picks (también copias de tipsters)
        for k in ("2026-12-15-verde-auto-x", "2026-12-15-balance-auto", "2026-12-15-escalera-por-un-gol"):
            self.assertTrue(any(n in k for n in H.NO_CUENTA))
        self.assertFalse(any(n in "2026-12-15-pick-tip-1" for n in H.NO_CUENTA))
        self.assertFalse(any(n in "2026-12-15-escalera" for n in H.NO_CUENTA))

if __name__ == "__main__":
    unittest.main()
