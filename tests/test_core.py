import unittest

from recording_space_preflight.core import MIB, estimate


class EstimateTests(unittest.TestCase):
    def calculate(self, **overrides):
        inputs = dict(
            sample_bytes=8 * MIB,
            sample_seconds=60,
            target_seconds=45 * 60,
            margin_percent=25,
            reserve_bytes=0,
            free_bytes=450 * MIB,
        )
        inputs.update(overrides)
        return estimate(**inputs)

    def test_documented_example(self):
        result = self.calculate()
        self.assertEqual(result.estimated_output_bytes, 360 * MIB)
        self.assertEqual(result.margin_bytes, 90 * MIB)
        self.assertEqual(result.required_free_bytes, 450 * MIB)
        self.assertTrue(result.fits_estimate)
        self.assertEqual(result.shortfall_bytes, 0)
        self.assertEqual(result.spare_after_requirement_bytes, 0)

    def test_rounds_up_twice(self):
        result = self.calculate(sample_bytes=1, sample_seconds=3, target_seconds=4,
                                margin_percent=1, free_bytes=3)
        self.assertEqual(result.estimated_output_bytes, 2)
        self.assertEqual(result.margin_bytes, 1)
        self.assertEqual(result.required_free_bytes, 3)
        self.assertTrue(result.fits_estimate)

    def test_one_byte_short(self):
        result = self.calculate(free_bytes=450 * MIB - 1)
        self.assertFalse(result.fits_estimate)
        self.assertEqual(result.shortfall_bytes, 1)
        self.assertEqual(result.spare_after_requirement_bytes, 0)

    def test_reserve_is_additional(self):
        result = self.calculate(reserve_bytes=10 * MIB, free_bytes=461 * MIB)
        self.assertEqual(result.required_free_bytes, 460 * MIB)
        self.assertEqual(result.spare_after_requirement_bytes, MIB)

    def test_zero_percent_reserve_and_free(self):
        result = self.calculate(margin_percent=0, reserve_bytes=0, free_bytes=0)
        self.assertEqual(result.margin_bytes, 0)
        self.assertEqual(result.shortfall_bytes, result.estimated_output_bytes)
        self.assertFalse(result.fits_estimate)

    def test_exact_with_large_integers(self):
        result = self.calculate(sample_bytes=2**60 + 1, sample_seconds=3,
                                target_seconds=3, margin_percent=0, free_bytes=2**60+1)
        self.assertEqual(result.estimated_output_bytes, 2**60 + 1)
        self.assertTrue(result.fits_estimate)

    def test_rejects_zero_sample_and_durations(self):
        for field in ("sample_bytes", "sample_seconds", "target_seconds"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.calculate(**{field: 0})

    def test_rejects_negative_nonnegative_values(self):
        for field in ("margin_percent", "reserve_bytes", "free_bytes"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.calculate(**{field: -1})

    def test_rejects_nonintegers_and_boolean(self):
        for value in (True, 1.5, "12", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.calculate(sample_bytes=value)

    def test_larger_duration_never_decreases_requirement(self):
        results = [self.calculate(sample_seconds=7, target_seconds=s).required_free_bytes
                   for s in range(1, 30)]
        self.assertEqual(results, sorted(results))
