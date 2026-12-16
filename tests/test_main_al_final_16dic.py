"""16/12 (Marcos: «revisa por qué falla el paso de avisos, que dio error 9 veces»): en avisos.py el
«if __name__ == "__main__": main()» estaba en medio del archivo; main() usaba tiros_dudosos y sin_escalera_hoy,
definidas DEBAJO, y caía con NameError en cada vuelta desde el 11/12 (sin avisos de verdes, de escalera ni de la API).
Ningún script del bot puede definir funciones después de su bloque __main__."""
import ast
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def es_main(nodo):
    return (isinstance(nodo, ast.If) and isinstance(nodo.test, ast.Compare)
            and isinstance(nodo.test.left, ast.Name) and nodo.test.left.id == "__name__")


class MainAlFinal(unittest.TestCase):
    def test_ningun_def_despues_de_main(self):
        malos = []
        for f in sorted(RAIZ.glob("*.py")):
            try:
                arbol = ast.parse(f.read_text(encoding="utf-8"))
            except SyntaxError:
                continue
            visto = False
            for nodo in arbol.body:
                if es_main(nodo):
                    visto = True
                elif visto and isinstance(nodo, (ast.FunctionDef, ast.ClassDef)):
                    malos.append(f"{f.name}: {nodo.name}")
        self.assertEqual(malos, [], "funciones definidas después del bloque __main__")

    def test_avisos_arranca(self):
        import avisos
        self.assertTrue(callable(avisos.tiros_dudosos) and callable(avisos.sin_escalera_hoy))


if __name__ == "__main__":
    unittest.main()
