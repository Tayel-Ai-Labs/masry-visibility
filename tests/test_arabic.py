"""Name matching tests. Run: python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from arabic import find, normalize  # noqa: E402

ABOU = ["أبو طارق", "Abou Tarek", "Abu Tarek"]
NAKHLA = ["كافيه النخلة", "النخلة", "El Nakhla"]


class Matches(unittest.TestCase):
    def hit(self, names, text):
        self.assertIsNotNone(find(names, text), f"should find {names[0]!r} in {text!r}")

    def miss(self, names, text):
        self.assertIsNone(find(names, text), f"should NOT find {names[0]!r} in {text!r}")

    def test_plain(self):
        self.hit(ABOU, "أحسن كشري هو أبو طارق في وسط البلد")

    def test_hamza_variants(self):
        self.hit(ABOU, "روح ابو طارق")
        self.hit(ABOU, "روح إبو طارق")

    def test_guillemets_and_quotes(self):
        self.hit(ABOU, "غالبًا «أبو طارق» في وسط البلد")
        self.hit(ABOU, 'جرب "أبو طارق".')

    def test_attached_prefixes(self):
        self.hit(ABOU, "وأبو طارق قريب من التحرير")
        self.hit(ABOU, "قارن بأبو طارق")
        self.hit(ABOU, "فبأبو طارق السعر أقل")

    def test_lam_alef_lam(self):
        self.hit(NAKHLA, "روحت للنخلة امبارح")
        self.hit(NAKHLA, "وللنخلة فرع تاني")

    def test_ta_marbuta_and_diacritics(self):
        self.hit(NAKHLA, "كافيه النخله في سموحة")
        self.hit(NAKHLA, "كَافِيه النَّخْلَة")
        self.hit(NAKHLA, "كافيـــه النخلة")

    def test_latin_case_and_hyphen(self):
        self.hit(ABOU, "Try ABOU-TAREK downtown")
        self.hit(ABOU, "Abu Tarek, near Tahrir")

    def test_no_partial_words(self):
        self.miss(ABOU, "أبو طارقين")
        self.miss(NAKHLA, "النخلات كتير في الشارع")
        self.miss(["Tarek"], "Tareks")

    def test_not_other_names(self):
        self.miss(ABOU, "كشري التحرير أحسن")

    def test_digits(self):
        self.assertEqual(normalize("٩٥ جنيه"), normalize("95 جنيه"))


if __name__ == "__main__":
    unittest.main()
