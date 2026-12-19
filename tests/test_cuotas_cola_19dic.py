import json, os, sys, tempfile, unittest
from datetime import datetime
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cuotas_frescas as CF


class CuotasCola(unittest.TestCase):
    """19/12: los picks de la cola también cogen la cuota fresca de bet365 antes de salir."""
    def correr(self, posts, nueva):
        d = tempfile.mkdtemp()
        viejo = CF.COLA
        CF.COLA = Path(d) / "cola.json"
        CF.COLA.write_text(json.dumps(posts), encoding="utf-8")
        try:
            CF.refrescar_cola(None, None, {}, datetime(2026, 12, 20, 13, 0, tzinfo=CF.MADRID), obtener=lambda *a: nueva)
            return json.loads(CF.COLA.read_text(encoding="utf-8"))
        finally:
            CF.COLA = viejo

    def pick(self, **k):
        p = {"id": "2026-12-20-pick-claude-cagliari-marca", "fecha": "2026-12-20T13:30",
             "sel": ["1|Total - Away|Over 0.5"], "cuotas": [1.50],
             "texto": "🇮🇹 Torino – Cagliari · 15:00\n\n🍀 Marca el Cagliari @1,50\n\n🧠 Stake 4/10"}
        p.update(k)
        return p

    def test_corrige_cuota_y_texto(self):
        p = self.correr([self.pick()], 1.62)[0]
        self.assertEqual(p["cuotas"], [1.62])
        self.assertIn("@1,62", p["texto"])

    def test_cambio_pequeno_no_toca(self):
        self.assertEqual(self.correr([self.pick()], 1.51)[0]["cuotas"], [1.50])

    def test_escalera_y_publicados_no_se_tocan(self):
        out = self.correr([self.pick(id="2026-12-20-escalera-r1"), self.pick(id="x", mensaje_id=5)], 1.9)
        self.assertEqual([p["cuotas"] for p in out], [[1.50], [1.50]])

    def test_fuera_de_ventana_no(self):
        self.assertEqual(self.correr([self.pick(fecha="2026-12-20T19:30")], 1.9)[0]["cuotas"], [1.50])


if __name__ == "__main__":
    unittest.main()
