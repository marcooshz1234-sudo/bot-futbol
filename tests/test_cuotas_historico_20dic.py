import gzip, json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cuotas_historico as CH


def proximo(hora, cuota, hist=None):
    return {"partido": {"fixture": {"id": 7, "date": "2026-12-20T17:00:00+00:00"}, "league": {"id": 135, "name": "Serie A"},
                        "teams": {"home": {"name": "Genoa"}, "away": {"name": "Udinese"}}},
            "cuotas_hora": hora, "cuotas": {"Goals Over/Under": [["Over 2.5", str(cuota)], ["Under 2.5", "2.00"]]},
            "cuotas_otras": {"Goals Over/Under": {"Over 2.5": 1.85}}, "cuotas_hist": hist or {}}


class CuotasHistorico(unittest.TestCase):
    """20/12: el archivo de cuotas guarda capturas reales y nunca da por buena una cuota tomada tras el inicio."""
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.prox = self.d / "proximos"; self.prox.mkdir()
        CH.ARCHIVO = self.d / "arch"

    def correr(self, ex, frescas=None):
        (self.prox / "7.json").write_text(json.dumps(ex))
        fr = self.d / "frescas.json"; fr.write_text(json.dumps(frescas or {}))
        CH.capturar(self.prox, fr)
        with gzip.open(CH.ARCHIVO / "2026-12" / "7.json.gz", "rt") as f:
            return json.load(f)

    def test_guarda_serie_linea_y_otras(self):
        d = self.correr(proximo("2026-12-20T10:00:00+00:00", 1.80))
        e = d["bet365"]["Goals Over/Under|Over 2.5"]
        self.assertEqual((e["linea"], e["seleccion"], e["serie"][0][1]), (2.5, "Over 2.5", 1.8))
        self.assertIn("Goals Over/Under|Over 2.5", d["otras"])
        self.assertEqual(d["ultima_antes_inicio"]["Goals Over/Under|Over 2.5"], ["2026-12-20T10:00", 1.8])

    def test_misma_cuota_alarga_y_cambio_anade(self):
        self.correr(proximo("2026-12-20T10:00:00+00:00", 1.80))
        self.correr(proximo("2026-12-20T12:00:00+00:00", 1.80))
        d = self.correr(proximo("2026-12-20T15:00:00+00:00", 1.72))
        s = d["bet365"]["Goals Over/Under|Over 2.5"]["serie"]
        self.assertEqual([(p[0], p[1], p[2]) for p in s], [("2026-12-20T10:00", 1.8, "2026-12-20T12:00"),
                                                           ("2026-12-20T15:00", 1.72, "2026-12-20T15:00")])
        self.assertEqual(d["ultima_antes_inicio"]["Goals Over/Under|Over 2.5"], ["2026-12-20T15:00", 1.72])

    def test_tras_el_inicio_no_cuenta(self):
        self.correr(proximo("2026-12-20T16:00:00+00:00", 1.80))
        d = self.correr(proximo("2026-12-20T17:30:00+00:00", 3.50), {"7": {"hora": "2026-12-20T17:40:00+00:00",
                                                                         "cuotas": {"Goals Over/Under": {"Over 2.5": 4.0}}}})
        s = d["bet365"]["Goals Over/Under|Over 2.5"]["serie"]
        self.assertEqual([p[1] for p in s], [1.8])
        self.assertEqual(d["ultima_antes_inicio"]["Goals Over/Under|Over 2.5"][1], 1.8)

    def test_frescas_se_anaden(self):
        d = self.correr(proximo("2026-12-20T10:00:00+00:00", 1.80),
                        {"7": {"hora": "2026-12-20T16:30:00+01:00", "cuotas": {"Goals Over/Under": {"Over 2.5": 1.75}}}})
        s = d["bet365"]["Goals Over/Under|Over 2.5"]["serie"]
        self.assertEqual(s[-1][:2], ["2026-12-20T15:30", 1.75])
        self.assertEqual(s[-1][3], "frescas")


if __name__ == "__main__":
    unittest.main()
