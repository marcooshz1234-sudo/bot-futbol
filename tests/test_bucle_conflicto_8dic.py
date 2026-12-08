"""08/12: el buenos días salió dos veces porque el bucle se quedó con un conflicto del autostash 40 min sin guardar.
El bucle tiene que resolverlo (sanear) después de cada pull."""
import re
import unittest
from pathlib import Path

WF = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "telegram.yml").read_text(encoding="utf-8")


class Bucle(unittest.TestCase):
    def test_sanear_definido(self):
        self.assertIn("sanear() {", WF)
        self.assertIn("--diff-filter=U", WF)

    def test_tras_cada_pull_con_autostash(self):
        for linea in WF.splitlines():
            if "git pull --rebase --autostash" in linea and "#" not in linea.split("git pull")[0]:
                self.assertIn("sanear", linea, linea.strip()[:80])


if __name__ == "__main__":
    unittest.main()
