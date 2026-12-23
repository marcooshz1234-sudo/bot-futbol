"""23/12 (Marcos: «que sea más coherente»): el reto de Threads del 22/12 juntaba en Leiria–Felgueiras
«Leiria marca 2+» con «Gana el Felgueiras». Una pata que dice que un equipo es mejor no va con otra que le pide
2+ goles al rival, en ningún generador de combis de Threads."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import threads_locas as T


def pata(m, o, fam, cuota=2.0, prob=0.5):
    return {"mercado": m, "opcion": o, "familia": fam, "cuota": cuota, "prob": prob, "texto": f"{m} {o}"}


class Coherencia(unittest.TestCase):
    def test_caso_leiria(self):
        self.assertTrue(T.incoherente(pata("Match Winner", "Away", "gana"), [pata("Total - Home", "Over 1.5", "marca")]))
        self.assertTrue(T.incoherente(pata("Total - Home", "Over 1.5", "marca"), [pata("Match Winner", "Away", "gana")]))

    def test_otros_contrarios(self):
        self.assertTrue(T.incoherente(pata("To Win Either Half", "Away", "gana"), [pata("Total - Home", "Over 1.5", "marca")]))
        self.assertTrue(T.incoherente(pata("Double Chance", "Home/Draw", "doble"), [pata("Total - Away", "Over 1.5", "marca")]))
        self.assertTrue(T.incoherente(pata("Match Winner", "Home", "gana"),
                                      [pata("To Score In Both Halves By Teams", "Away", "marca")]))

    def test_lo_coherente_sigue(self):
        # el Porto B gana una parte y marca 2+, córners del que pierde, el que gana marca 1+ del rival
        self.assertFalse(T.incoherente(pata("To Win Either Half", "Home", "gana"), [pata("Total - Home", "Over 1.5", "marca")]))
        self.assertFalse(T.incoherente(pata("Match Winner", "Away", "gana"), [pata("Home Corners Over/Under", "Over 5.5", "corners")]))
        self.assertFalse(T.incoherente(pata("Match Winner", "Away", "gana"), [pata("Total - Home", "Over 0.5", "marca")]))

    def test_combi_no_las_junta(self):
        import datetime as dt
        pt = {"fid": 1, "ini": dt.datetime(2026, 12, 22, 19), "patas": [
            pata("Home Corners Over/Under", "Over 5.5", "corners", 2.0, 0.60),
            pata("Total - Home", "Over 1.5", "marca", 2.0, 0.58),
            pata("Match Winner", "Away", "gana", 3.3, 0.55),
            pata("Goals Over/Under", "Over 2.5", "goles", 1.9, 0.50)]}
        otros = [{"fid": 10 + i, "ini": dt.datetime(2026, 12, 22, 20), "patas": [pata("Corners Over Under", "Over 8.5", "corners", 2.0, 0.5),
                                                                                  pata("Goals Over/Under", "Over 2.5", "goles", 2.1, 0.5)]} for i in range(6)]
        viejo, T.respaldado = T.respaldado, (lambda *a: True)
        self.addCleanup(setattr, T, "respaldado", viejo)
        for semilla in ("a", "b", "c", "reto"):
            r = T.combi_cuota([pt] + otros, 1000, semilla, {})
            if not r:
                continue
            mias = [p for q, p in r[0] if q["fid"] == 1]
            for i, p in enumerate(mias):
                self.assertFalse(T.incoherente(p, mias[:i] + mias[i + 1:]), [x["texto"] for x in mias])


if __name__ == "__main__":
    unittest.main()
