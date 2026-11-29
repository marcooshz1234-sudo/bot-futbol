"""29/11: el «Everton marca» (pick de las 11:30, programado el 27/11) no salió porque la escalera, elegida después,
llevaba el mismo pick. La escalera ya no coge partidos con pick en Telegram ese día. Y el vigilante no avisa de
«no ha salido en Threads» por los picks sueltos (solo van a Telegram desde el 16/11)."""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


class EscaleraSinPicksTG(unittest.TestCase):
    def test_escalera_excluye_lo_de_telegram(self):
        s = (RAIZ / "escalera.py").read_text(encoding="utf-8")
        self.assertIn('ya_publicadas(fecha, excluir=f"{fecha}-escalera", red="telegram")', s)
        self.assertRegex(s, r'in ya_tg or \(not relajado and str\(p\["partido_id"\]\) in partidos_tg\)')

    def test_vigilante_no_avisa_de_picks_sueltos(self):
        s = (RAIZ / "vigilante.py").read_text(encoding="utf-8")
        self.assertIn("R.pick_suelto(p)", s)


if __name__ == "__main__":
    unittest.main()
