import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bot
import combis_dia as C


class YaPublicadas(unittest.TestCase):
    def test_redes_a_none_no_es_haber_salido(self):
        with tempfile.TemporaryDirectory() as td:
            pub = Path(td) / "publicaciones"
            pub.mkdir()
            (pub / "cola.json").write_text("[]")
            (pub / "auto.json").write_text(json.dumps([{"id": "2026-12-27-pick-seguro", "sel": ["1|Total - Home|Over 0.5"]},
                                                       {"id": "2026-12-27-pick-seguro-2", "sel": ["2|Total - Home|Over 0.5"]}]))
            (pub / "enviados.json").write_text(json.dumps({"2026-12-27-pick-seguro-2": {"enviado": True, "mensaje_id": 5}}))
            (pub / "enviados_redes.json").write_text(json.dumps({"2026-12-27-pick-seguro": {"redes": {"threads": None}}}))
            (pub / "control.json").write_text("{}")
            with patch.object(bot, "RAIZ", Path(td)):
                out = C.ya_publicadas("2026-12-27", red="telegram")
        self.assertEqual(out.get("1|Total - Home|Over 0.5", 0), 0)
        self.assertEqual(out.get("2|Total - Home|Over 0.5", 0), 1)


if __name__ == "__main__":
    unittest.main()
