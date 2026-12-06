import unittest

from src.insights import extract_insights
from src.response_mapper import map_results
from src.trends import analyze_trends


def _sentiment(label: str) -> dict:
    scores = {"Positive": 0.1, "Negative": 0.1, "Neutral": 0.1, "Mixed": 0.1}
    scores[label.capitalize()] = 0.7
    return {"Sentiment": label, "SentimentScore": scores}


class InsightsTrendsTests(unittest.TestCase):
    def setUp(self) -> None:
        labels = ["POSITIVE", "NEGATIVE", "NEUTRAL", "MIXED"] * 2
        comments = [{"text": f"comentario {i}"} for i in range(len(labels))]
        sentiments = {i: _sentiment(label) for i, label in enumerate(labels)}
        phrases = {
            i: {"KeyPhrases": [{"Text": "servicio"}, {"Text": "entrega"}]}
            for i in range(len(labels))
        }
        self.results = map_results(comments, sentiments, phrases)["results"]

    def test_extract_insights_handles_string_key_phrases(self) -> None:
        insights = extract_insights(self.results)
        self.assertIsInstance(insights, dict)
        self.assertIn("patterns", insights)

    def test_analyze_trends_handles_string_key_phrases(self) -> None:
        trends = analyze_trends(self.results)
        self.assertIsInstance(trends, dict)
        self.assertEqual(trends["emerging_themes"], [])
        self.assertEqual(trends["shifting_perception"], [])
        self.assertEqual(trends["recommendations"], [])
        self.assertEqual(
            trends["sentiment_trends"]["overallTrend"]["direction"],
            "insufficient_data",
        )
        self.assertEqual(
            [t["theme"] for t in trends["recurring_themes"]],
            ["entrega", "servicio"],
        )

    def test_untimestamped_comments_omit_temporal_alerts_and_are_order_invariant(self) -> None:
        comments = [
            {"sentiment": "POSITIVE", "keyPhrases": ["entrega"]},
            {"sentiment": "POSITIVE", "keyPhrases": ["entrega"]},
            {"sentiment": "NEGATIVE", "keyPhrases": ["entrega"]},
            {"sentiment": "NEGATIVE", "keyPhrases": ["entrega"]},
        ]
        forward = analyze_trends(comments)
        reversed_result = analyze_trends(list(reversed(comments)))

        self.assertEqual(forward, reversed_result)
        self.assertEqual(forward["shifting_perception"], [])
        self.assertEqual(forward["emerging_themes"], [])
        self.assertEqual(forward["recommendations"], [])
        self.assertEqual(len(forward["recurring_themes"]), 1)
        self.assertEqual(forward["recurring_themes"][0]["theme"], "entrega")
        self.assertEqual(forward["recurring_themes"][0]["frequency"], 4)

    def test_identical_timestamps_omit_temporal_alerts(self) -> None:
        same_ts = "2026-01-10T10:00:00Z"
        comments = [
            {"sentiment": "POSITIVE", "keyPhrases": ["entrega"], "timestamp": same_ts},
            {"sentiment": "POSITIVE", "keyPhrases": ["entrega"], "timestamp": same_ts},
            {"sentiment": "NEGATIVE", "keyPhrases": ["entrega"], "timestamp": same_ts},
            {"sentiment": "NEGATIVE", "keyPhrases": ["entrega"], "timestamp": same_ts},
        ]
        trends = analyze_trends(comments)
        self.assertEqual(trends["shifting_perception"], [])
        self.assertEqual(trends["emerging_themes"], [])
        self.assertEqual(trends["recommendations"], [])

    def test_timestamped_shifting_perception_is_order_invariant(self) -> None:
        comments = [
            {"sentiment": "POSITIVE", "keyPhrases": ["entrega"], "timestamp": "2026-01-10T10:00:00Z"},
            {"sentiment": "POSITIVE", "keyPhrases": ["entrega"], "timestamp": "2026-01-10T10:30:00Z"},
            {"sentiment": "NEGATIVE", "keyPhrases": ["entrega"], "timestamp": "2026-01-10T14:00:00Z"},
            {"sentiment": "NEGATIVE", "keyPhrases": ["entrega"], "timestamp": "2026-01-10T14:30:00Z"},
        ]
        forward = analyze_trends(comments)
        reversed_result = analyze_trends(list(reversed(comments)))

        self.assertEqual(forward, reversed_result)
        self.assertEqual(len(forward["shifting_perception"]), 1)
        self.assertEqual(forward["shifting_perception"][0]["topic"], "entrega")
        self.assertEqual(forward["shifting_perception"][0]["direction"], "declining")
        self.assertEqual(forward["sentiment_trends"]["overallTrend"]["direction"], "declining")
        categories = {r["category"] for r in forward["recommendations"]}
        self.assertIn("shifting_perception", categories)
        self.assertIn("sentiment_trend", categories)

    def test_timestamped_emerging_themes_distinguishes_new_from_steady(self) -> None:
        comments = [
            {"sentiment": "NEGATIVE", "keyPhrases": ["precio"], "timestamp": "2026-01-10T09:00:00Z"},
            {"sentiment": "NEGATIVE", "keyPhrases": ["precio"], "timestamp": "2026-01-10T09:30:00Z"},
            {"sentiment": "NEGATIVE", "keyPhrases": ["precio"], "timestamp": "2026-01-10T10:00:00Z"},
            {"sentiment": "NEGATIVE", "keyPhrases": ["precio", "entrega"], "timestamp": "2026-01-10T15:00:00Z"},
            {"sentiment": "NEGATIVE", "keyPhrases": ["precio", "entrega"], "timestamp": "2026-01-10T15:30:00Z"},
            {"sentiment": "NEGATIVE", "keyPhrases": ["precio", "entrega"], "timestamp": "2026-01-10T16:00:00Z"},
        ]
        forward = analyze_trends(comments)
        reversed_result = analyze_trends(list(reversed(comments)))

        self.assertEqual(forward, reversed_result)
        self.assertEqual([t["theme"] for t in forward["emerging_themes"]], ["entrega"])
        self.assertEqual(forward["emerging_themes"][0]["earlyFrequency"], 0)
        self.assertEqual(forward["emerging_themes"][0]["lateFrequency"], 3)
        recurring_names = {t["theme"] for t in forward["recurring_themes"]}
        self.assertEqual(recurring_names, {"precio", "entrega"})
        categories = {r["category"] for r in forward["recommendations"]}
        self.assertIn("emerging_themes", categories)


if __name__ == "__main__":
    unittest.main()
