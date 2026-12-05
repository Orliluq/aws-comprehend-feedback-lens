import base64
import json
import logging
import os
from typing import Any

from botocore.exceptions import ClientError

from .comprehend_service import ComprehendProcessingError, ComprehendService
from .response_mapper import map_results
from .validators import ValidationError, validate_request

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
comprehend_service = ComprehendService()


def _response(status_code: int, payload: object | None) -> dict[str, Any]:
    body = "" if payload is None else json.dumps(payload, ensure_ascii=False)
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json; charset=utf-8",
            "Access-Control-Allow-Origin": os.environ.get("ALLOWED_ORIGIN", "*"),
            "Access-Control-Allow-Headers": "content-type",
            "Access-Control-Allow-Methods": "OPTIONS,POST",
        },
        "body": body,
    }


def _decode_body(event: dict[str, Any]) -> object:
    body = event.get("body")
    if not isinstance(body, str):
        raise ValidationError("The request body must contain JSON.")

    if event.get("isBase64Encoded"):
        try:
            body = base64.b64decode(body, validate=True).decode("utf-8")
        except (ValueError, UnicodeDecodeError) as error:
            raise ValidationError("The request body is not valid base64-encoded UTF-8.") from error

    try:
        return json.loads(body)
    except json.JSONDecodeError as error:
        raise ValidationError("The request body is not valid JSON.") from error


def lambda_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    if event.get("requestContext", {}).get("http", {}).get("method") == "OPTIONS":
        return _response(204, None)

    try:
        payload = _decode_body(event)
        language_code, comments = validate_request(payload)
        sentiment_results, key_phrase_results = comprehend_service.analyze(
            comments, language_code
        )
        return _response(
            200, map_results(comments, sentiment_results, key_phrase_results)
        )
    except ValidationError as error:
        return _response(error.status_code, {"error": str(error)})
    except ComprehendProcessingError as error:
        logger.warning("Comprehend could not process a batch: %s", error)
        return _response(
            502, {"error": "Amazon Comprehend could not process all comments."}
        )
    except ClientError as error:
        error_code = error.response.get("Error", {}).get("Code", "Unknown")
        logger.exception("Amazon Comprehend request failed (%s).", error_code)
        status_code = 503 if error_code in {
            "InternalServerException",
            "RequestTimeout",
            "ServiceUnavailableException",
            "ThrottlingException",
        } else 502
        return _response(
            status_code, {"error": "Amazon Comprehend is temporarily unavailable."}
        )
    except Exception:
        logger.exception("Unexpected error while analyzing comments.")
        return _response(500, {"error": "An unexpected error occurred."})
