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


if __name__ == "__main__":
    unittest.main()
