import unittest
import sistema_picks as SP

def P(i, sel, c, f=0.8, det="Equipo 9/10 · Otro 9/10"):
    return {"id": i, "sel": [sel], "cuotas": [c], "fuerza": f, "detalle": det, "_auto": True, "fecha": "2026-12-12T12:00"}

class Variedad(unittest.TestCase):
    def test_ambos_y_gol_1t_vuelven(self):
        self.assertEqual(SP.clase("Both Teams Score", "Yes"), "normal")
        self.assertEqual(SP.clase("Goals Over/Under First Half", "Over 0.5"), "normal")
        self.assertEqual(SP.clase("Goals Over/Under First Half", "Under 1.5"), "prohibido")
        self.assertEqual(SP.clase("Both Teams Score", "No"), "prohibido")

    def test_max_2_por_tipo_y_5_al_dia(self):
        posts = [P(f"c{i}", f"{100+i}|Away Corners Over/Under|Over 2.5", 1.6) for i in range(4)]
        posts += [P(f"g{i}", f"{200+i}|Both Teams Score|Yes", 1.6) for i in range(4)]
        posts += [P(f"r{i}", f"{300+i}|Double Chance|Draw/Away", 1.6) for i in range(4)]
        plan = SP.plan_dia("2026-12-12", posts)
        sale = [k for k, v in plan.items() if v[0] in ("sale", "menor")]
        self.assertLessEqual(len(sale), 5)
        for t in "cgr":
            self.assertLessEqual(sum(1 for k in sale if k.startswith(t)), 2)

    def test_jugador_78_y_muestra(self):
        self.assertEqual(SP.LISTON_DURO, 0.78)
        self.assertEqual(SP.prob_bot({"fuerza": 0.86, "detalle": "Quansah 8/8"}), 0.86)

if __name__ == "__main__":
    unittest.main()
