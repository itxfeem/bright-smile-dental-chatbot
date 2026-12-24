import unittest

from bright_smile.catalogue import (TREATMENTS, catalogue_text,
                                    find_treatment, format_price,
                                    get_treatment)
from bright_smile.validation import (format_phone_display, is_valid_phone,
                                     normalize_phone, parse_yes_no,
                                     validate_name)


class CatalogueTests(unittest.TestCase):
    def test_catalogue_not_empty_and_ids_unique(self):
        self.assertGreaterEqual(len(TREATMENTS), 8)
        self.assertEqual(len({t.id for t in TREATMENTS}), len(TREATMENTS))

    def test_prices_sane(self):
        for t in TREATMENTS:
            self.assertGreater(t.price_min_pkr, 0)
            self.assertGreaterEqual(t.price_max_pkr, t.price_min_pkr)
            self.assertGreater(t.duration_minutes, 0)

    def test_find_by_english_and_urdu_alias(self):
        self.assertEqual(find_treatment("I need a root canal").id,
                         "root_canal")
        self.assertEqual(find_treatment("mujhe safai chahiye").id,
                         "cleaning")
        self.assertEqual(find_treatment("daant nikalwana hai").id,
                         "extraction")
        self.assertEqual(find_treatment("bharai karwani hai").id, "filling")

    def test_find_unknown_returns_none(self):
        self.assertIsNone(find_treatment("xyzzy plover"))
        self.assertIsNone(find_treatment(""))

    def test_alias_word_boundaries(self):
        # "cap" must not fire inside "capacity".
        self.assertIsNone(find_treatment("what is your capacity"))

    def test_format_price(self):
        cleaning = get_treatment("cleaning")
        self.assertEqual(format_price(cleaning), "PKR 3,000-6,000")

    def test_catalogue_text_bilingual(self):
        self.assertIn("PKR", catalogue_text("en"))
        self.assertIn("sample prices", catalogue_text("ur"))


class PhoneTests(unittest.TestCase):
    def test_accepted_formats_normalize(self):
        for raw in ("0300 1234567", "0300-1234567", "+92 300 1234567",
                    "+923001234567", "00923001234567", "923001234567",
                    "(0300) 1234567"):
            self.assertEqual(normalize_phone(raw), "+923001234567", raw)

    def test_rejected_numbers(self):
        for raw in ("", "12345", "042 35712345", "+1 555 123 4567",
                    "0300 12345", "0300 12345678", "abcdefghij",
                    "0200 1234567"):
            self.assertIsNone(normalize_phone(raw), raw)
            self.assertFalse(is_valid_phone(raw), raw)

    def test_display_format(self):
        self.assertEqual(format_phone_display("+923001234567"),
                         "+92 300 1234567")
        self.assertEqual(format_phone_display("odd"), "odd")


class NameTests(unittest.TestCase):
    def test_valid_names_cleaned(self):
        self.assertEqual(validate_name("  ali   raza "), "Ali Raza")
        self.assertEqual(validate_name("Fatima"), "Fatima")

    def test_invalid_names(self):
        for raw in ("", "A", "Ali123", "123", "Ali@Raza", "x" * 61):
            self.assertIsNone(validate_name(raw), raw)


class YesNoTests(unittest.TestCase):
    def test_yes_variants(self):
        for text in ("yes", "Yes!", "haan", "ji", "theek hai", "ok"):
            self.assertTrue(parse_yes_no(text), text)

    def test_no_variants(self):
        for text in ("no", "nahi", "nahin", "cancel"):
            self.assertFalse(parse_yes_no(text), text)

    def test_unclear(self):
        self.assertIsNone(parse_yes_no("maybe later"))


if __name__ == "__main__":
    unittest.main()
