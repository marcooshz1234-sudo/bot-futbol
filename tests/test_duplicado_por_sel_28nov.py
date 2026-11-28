"""28/11: el «Más de 1,5 goles en la 2.ª parte» del Madrid–Alavés no salió porque su línea de pick era igual que la
del Hamburgo–Bayern (otro partido). Con «sel» en los dos posts, el duplicado se mira por selección."""
import unittest
import comprobar_post as C

T = "Vamos con otro pick 👇\n\n{p}\n\n🍀 Más de 1,5 goles en la 2.ª parte @1,53\n\n👨‍💻 dato"


class DuplicadoPorSel(unittest.TestCase):
    def setUp(self):
        self.ham = {"id": "2026-11-28-pick-extra-hamburgo", "sel": ["1575235|Goals Over/Under - Second Half|Over 1.5"],
                    "texto": T.format(p="🇩🇪 Hamburgo – Bayern"), "enviado": "2026-11-28T11:30"}

    def test_otro_partido_misma_linea_sale(self):
        mad = {"id": "2026-11-28-pick-extra-madrid", "sel": ["1570470|Goals Over/Under - Second Half|Over 1.5"],
               "texto": T.format(p="🇪🇸 Real Madrid – Alavés"), "solo_en": ["telegram"]}
        self.assertIsNone(C.duplicado(mad, cola=[self.ham]))

    def test_misma_sel_no_sale(self):
        otro = {"id": "2026-11-28-pick-extra-ham2", "sel": list(self.ham["sel"]),
                "texto": T.format(p="🇩🇪 Hamburgo – Bayern"), "solo_en": ["telegram"]}
        self.assertIsNotNone(C.duplicado(otro, cola=[self.ham]))

    def test_sin_sel_sigue_por_texto(self):
        a = {"id": "2026-11-28-x", "texto": T.format(p="A"), "solo_en": ["telegram"]}
        b = dict(self.ham); b.pop("sel")
        self.assertIsNotNone(C.duplicado(a, cola=[b]))


if __name__ == "__main__":
    unittest.main()
