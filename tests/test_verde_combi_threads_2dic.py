"""02/12 (Marcos: «cuando acertemos una combi también tiene que salir en Threads»): el verde del partidazo
Newcastle–United (@6,35 aprox., varias patas del mismo partido) se quedó esperando su OK."""
import unittest
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "verdes_auto.py").read_text(encoding="utf-8")


class VerdeCombiThreads(unittest.TestCase):
    def test_mismo_partido_con_cuota_aprox_sale_sola(self):
        self.assertIn('if duda and "mismo partido" in duda and (orig.get("cuota_calculada") or "aprox" in orig.get("texto", "")):', SRC)
        self.assertIn('r"\\1 aprox."', SRC)

    def test_las_demas_dudas_siguen(self):
        import verdes_auto as V
        self.assertEqual(V.dudas({"picks": [{"estado": "verde", "definitivo": False}], "cuota": 3}),
                         "el resultado de alguna pata aún no está confirmado")


if __name__ == "__main__":
    unittest.main()


class HiloEnLasDosColas(unittest.TestCase):
    def test_hilo_original_mira_cola_y_auto(self):
        src = (Path(__file__).resolve().parent.parent / "redes.py").read_text(encoding="utf-8")
        self.assertIn("return id_publicado(r1.get(\"threads\")) or id_publicado(r2.get(\"threads\"))", src)
