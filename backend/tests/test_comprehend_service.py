import unittest
from unittest.mock import Mock

from src.comprehend_service import ComprehendProcessingError, ComprehendService


class ComprehendServiceTests(unittest.TestCase):
    def test_analyzes_sentiment_and_key_phrases_in_batches(self) -> None:
        client = Mock()
        client.batch_detect_sentiment.return_value = {
            "ResultList": [
                {"Index": 0, "Sentiment": "POSITIVE"},
                {"Index": 1, "Sentiment": "NEGATIVE"},
            ],
            "ErrorList": [],
        }
        client.batch_detect_key_phrases.return_value = {
            "ResultList": [
                {"Index": 0, "KeyPhrases": [{"Text": "buen servicio"}]},
                {"Index": 1, "KeyPhrases": [{"Text": "atencion"}]},
            ],
            "ErrorList": [],
        }
        service = ComprehendService(client)

        sentiment, phrases = service.analyze(
            [{"text": "Bueno"}, {"text": "Malo"}], "es"
        )

        self.assertEqual(sentiment[1]["Sentiment"], "NEGATIVE")
        self.assertEqual(phrases[0]["KeyPhrases"][0]["Text"], "buen servicio")
        self.assertEqual(client.batch_detect_sentiment.call_count, 1)
        self.assertEqual(client.batch_detect_key_phrases.call_count, 1)

    def test_raises_when_comprehend_reports_document_errors(self) -> None:
        client = Mock()
        client.batch_detect_sentiment.return_value = {
            "ResultList": [],
            "ErrorList": [{"Index": 0, "ErrorCode": "InternalServerException"}],
        }
        service = ComprehendService(client)

        with self.assertRaises(ComprehendProcessingError):
            service.analyze([{"text": "Comentario"}], "es")

    def test_maps_indexes_across_multiple_batches(self) -> None:
        client = Mock()
        client.batch_detect_sentiment.side_effect = [
            {"ResultList": [{"Index": index} for index in range(25)], "ErrorList": []},
            {"ResultList": [{"Index": 0}], "ErrorList": []},
        ]
        client.batch_detect_key_phrases.side_effect = [
            {"ResultList": [{"Index": index} for index in range(25)], "ErrorList": []},
            {"ResultList": [{"Index": 0}], "ErrorList": []},
        ]
        service = ComprehendService(client)

        sentiment, _ = service.analyze(
            [{"text": str(index)} for index in range(26)], "en"
        )

        self.assertEqual(len(sentiment), 26)
        self.assertIn(25, sentiment)


if __name__ == "__main__":
    unittest.main()
