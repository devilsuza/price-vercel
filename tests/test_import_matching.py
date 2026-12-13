import unittest

import app


class ImportMatchingTests(unittest.TestCase):
    def test_clean_barcode_removes_excel_decimal_suffix(self):
        self.assertEqual(app.clean_barcode("12345.0"), "12345")

    def test_clean_barcode_expands_scientific_notation(self):
        self.assertEqual(app.clean_barcode("1.23456E+11"), "123456000000")

    def test_lookup_variants_include_leading_zero_normalization(self):
        variants = app.barcode_lookup_variants("001234")
        self.assertIn("001234", variants)
        self.assertIn("1234", variants)


if __name__ == "__main__":
    unittest.main()
