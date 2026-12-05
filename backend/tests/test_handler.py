import json
import unittest
from unittest.mock import patch

from src import handler
from src.comprehend_service import ComprehendProcessingError
from src.validators import ValidationError, validate_request


class HandlerTests(unittest.TestCase):
    def test_returns_analysis_for_valid_request(self) -> None:
        sentiment = {
            0: {
                "Sentiment": "POSITIVE",
                "SentimentScore": {
                    "Positive": 0.9,
                    "Negative": 0.02,
                    "Neutral": 0.07,
                    "Mixed": 0.01,
                },
            }
        }
        phrases = {0: {"KeyPhrases": [{"Text": "buen servicio"}]}}
        with patch.object(
            handler.comprehend_service, "analyze", return_value=(sentiment, phrases)
        ):
            response = handler.lambda_handler(
                {
                    "body": json.dumps(
                        {
                            "languageCode": "es",
                            "comments": [{"id": "1", "text": "Muy bueno"}],
                        }
                    )
                },
                None,
            )

        body = json.loads(response["body"])
        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(body["results"][0]["sentiment"], "POSITIVE")
        self.assertEqual(body["summary"]["positive"], 1)

    def test_rejects_invalid_json_without_calling_comprehend(self) -> None:
        with patch.object(handler.comprehend_service, "analyze") as analyze:
            response = handler.lambda_handler({"body": "{"}, None)

        self.assertEqual(response["statusCode"], 400)
        analyze.assert_not_called()

    def test_returns_gateway_error_for_partial_service_failure(self) -> None:
        with patch.object(
            handler.comprehend_service,
            "analyze",
            side_effect=ComprehendProcessingError("document error"),
        ):
            response = handler.lambda_handler(
                {
                    "body": json.dumps(
                        {"languageCode": "en", "comments": [{"text": "Text"}]}
                    )
                },
                None,
            )

        self.assertEqual(response["statusCode"], 502)
        self.assertNotIn("document error", response["body"])

    def test_returns_cors_headers_on_preflight(self) -> None:
        response = handler.lambda_handler(
            {"requestContext": {"http": {"method": "OPTIONS"}}}, None
        )

        self.assertEqual(response["statusCode"], 204)
        self.assertIn("Access-Control-Allow-Origin", response["headers"])


class ValidationTests(unittest.TestCase):
    def test_accepts_supported_language_and_trims_comment_text(self) -> None:
        language, comments = validate_request(
            {"languageCode": "pt", "comments": [{"text": "  Olá  "}]}
        )

        self.assertEqual(language, "pt")
        self.assertEqual(comments, [{"text": "Olá"}])

    def test_rejects_text_over_utf8_byte_limit(self) -> None:
        with self.assertRaises(ValidationError):
            validate_request(
                {"languageCode": "es", "comments": [{"text": "á" * 2501}]}
            )

    def test_rejects_more_than_250_comments(self) -> None:
        with self.assertRaises(ValidationError) as context:
            validate_request(
                {
                    "languageCode": "en",
                    "comments": [{"text": "Text"} for _ in range(251)],
                }
            )

        self.assertEqual(context.exception.status_code, 413)


if __name__ == "__main__":
    unittest.main()
