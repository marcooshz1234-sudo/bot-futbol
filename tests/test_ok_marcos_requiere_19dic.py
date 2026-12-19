import unittest, sys, os
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import publicar_telegram as PT

class OkMarcosRequiereOk(unittest.TestCase):
    """19/12: la escalera con requiere_ok + ok_marcos no salía (solo valía control.aprobados)."""
    def test_ok_marcos_aprueba(self):
        ahora = datetime(2026, 12, 19, 13, 10, tzinfo=PT.MADRID)
        p = {"id": "2026-12-19-escalera-r1", "fecha": "2026-12-19T11:35", "requiere_ok": True, "ok_marcos": True}
        self.assertEqual(PT.ok_marcos_desde(p, ahora), "2026-12-19T13:10")   # hora pasada: cuenta desde ahora

    def test_hora_futura_se_respeta(self):
        ahora = datetime(2026, 12, 19, 13, 10, tzinfo=PT.MADRID)
        p = {"id": "x", "fecha": "2026-12-19T14:00", "requiere_ok": True, "ok_marcos": True}
        self.assertEqual(PT.ok_marcos_desde(p, ahora), "2026-12-19T14:00")

    def test_sin_ok_marcos_sigue_esperando(self):
        ahora = datetime(2026, 12, 19, 13, 10, tzinfo=PT.MADRID)
        self.assertIsNone(PT.ok_marcos_desde({"id": "x", "fecha": "2026-12-19T11:35", "requiere_ok": True}, ahora))

if __name__ == "__main__":
    unittest.main()
