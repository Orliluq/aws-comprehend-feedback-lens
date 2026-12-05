import unittest

from metrics import calculate_metrics


class MetricsTests(unittest.TestCase):
    def test_computes_accuracy_and_macro_metrics(self) -> None:
        result = calculate_metrics(
            ["POSITIVE", "NEGATIVE", "NEUTRAL"],
            ["POSITIVE", "NEUTRAL", "NEUTRAL"],
        )

        self.assertAlmostEqual(result["accuracy"], 2 / 3)
        self.assertAlmostEqual(result["perClass"]["POSITIVE"]["precision"], 1.0)
        self.assertAlmostEqual(result["perClass"]["NEGATIVE"]["recall"], 0.0)
        self.assertEqual(
            result["confusionMatrix"]["NEGATIVE"]["NEUTRAL"],
            1,
        )

    def test_rejects_mismatched_labels(self) -> None:
        with self.assertRaises(ValueError):
            calculate_metrics(["POSITIVE"], [])

    def test_rejects_unknown_sentiment(self) -> None:
        with self.assertRaises(ValueError):
            calculate_metrics(["UNKNOWN"], ["POSITIVE"])


if __name__ == "__main__":
    unittest.main()
