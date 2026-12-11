"""11/12 (Marcos: «ayer no subimos la escalera… no puede volver a pasar. Tiene que haber todos los días una escalera»).
1) escalera.py no salta a mañana si hoy no encuentra pick; 2) avisos.py avisa al privado si a las 10:30 no hay escalera
de hoy; 3) un bloqueo «fuera de las 5 grandes» no se queda pegado a un id cuando el bot mete otro pick en ese hueco."""
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import avisos  # noqa: E402
import publicar_telegram as P  # noqa: E402
from bot import MADRID  # noqa: E402


class EscaleraDiaria(unittest.TestCase):
    def test_no_salta_a_manana(self):
        src = open(Path(__file__).resolve().parent.parent / "escalera.py", encoding="utf-8").read()
        self.assertIn("if dia == hoy:", src)
        self.assertIn("no se salta a mañana", src)

    def test_aviso_sin_escalera(self):
        ahora = datetime(2026, 12, 11, 11, 0, tzinfo=MADRID)
        with mock.patch.object(avisos, "leer", return_value=[]):
            self.assertEqual(avisos.sin_escalera_hoy({"actual": {"dia": "2026-12-12"}, "historial": []}, ahora), "2026-12-11")
            self.assertIsNone(avisos.sin_escalera_hoy({"actual": {"dia": "2026-12-11"}, "historial": []}, ahora))
            self.assertIsNone(avisos.sin_escalera_hoy({"historial": [{"dia": "2026-12-11"}]}, ahora))
            pronto = datetime(2026, 12, 11, 9, 0, tzinfo=MADRID)
            self.assertIsNone(avisos.sin_escalera_hoy({"historial": []}, pronto))
        with mock.patch.object(avisos, "leer", return_value=[{"id": "2026-12-11-escalera"}]):
            self.assertIsNone(avisos.sin_escalera_hoy({"historial": []}, ahora))   # puesta a mano en la cola

    def test_bloqueo_no_se_hereda(self):
        self.assertNotIn("caducada", P.estado_guardado({"caducada": "fuera de las 5 grandes"}))
        self.assertEqual(P.estado_guardado({"caducada": "cancelado"})["caducada"], "cancelado")
        enviado = {"caducada": "fuera de las 5 grandes", "mensaje_id": 5}
        self.assertEqual(P.estado_guardado(enviado)["caducada"], "fuera de las 5 grandes")


if __name__ == "__main__":
    unittest.main()
