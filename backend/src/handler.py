import base64
import json
import logging
import os
from typing import Any

from botocore.exceptions import ClientError

from .comprehend_service import ComprehendProcessingError, ComprehendService
from .response_mapper import map_results
from .validators import ValidationError, validate_request

# Optional imports - gracefully handle if modules don't exist
try:
    from .insights import extract_insights
    HAS_INSIGHTS = True
except ImportError:
    HAS_INSIGHTS = False
    
try:
    from .trends import analyze_trends
    HAS_TRENDS = True
except ImportError:
    HAS_TRENDS = False
    
try:
    from .persistence import save_results
    HAS_PERSISTENCE = True
except ImportError:
    HAS_PERSISTENCE = False
    
try:
    from .async_processor import queue_analysis
    HAS_ASYNC = True
except ImportError:
    HAS_ASYNC = False

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
comprehend_service = ComprehendService()


def _send_custom_metrics(language_code: str, sentiment_result: str, num_comments: int):
    """Send custom metrics to CloudWatch for monitoring and dashboarding."""
    try:
        import boto3
        cloudwatch = boto3.client("cloudwatch")
        
        namespace = "FeedbackLens"
        
        metrics = [
            {
                "MetricName": "SentimentAnalysisCount",
                "Dimensions": [
                    {"Name": "Language", "Value": language_code},
                    {"Name": "Sentiment", "Value": sentiment_result}
                ],
                "Value": 1,
                "Unit": "Count"
            },
            {
                "MetricName": "CommentsProcessed",
                "Dimensions": [{"Name": "Language", "Value": language_code}],
                "Value": num_comments,
                "Unit": "Count"
            }
        ]
        
        cloudwatch.put_metric_data(
            Namespace=namespace,
            MetricData=metrics
        )
        logger.info("Custom metrics sent successfully")
    except Exception as e:
        logger.warning("Failed to send custom metrics: %s", e)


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
        
        # Generate results
        results = map_results(comments, sentiment_results, key_phrase_results)
        
        # Send custom metrics
        try:
            summary = results.get("summary", {})
            total_sentiment = summary.get("positive", 0) + summary.get("negative", 0) + summary.get("neutral", 0) + summary.get("mixed", 0)
            if total_sentiment > 0:
                # Determine most common sentiment
                max_sentiment = max(summary.items(), key=lambda x: x[1])[0] if summary else "unknown"
                _send_custom_metrics(language_code, max_sentiment, len(comments))
        except Exception as e:
            logger.warning("Failed to send custom metrics: %s", e)
        
        # Generate intelligent insights (if available)
        if HAS_INSIGHTS:
            try:
                insights = extract_insights(results.get("results", []))
                results["insights"] = insights
            except Exception as e:
                logger.warning("Failed to generate insights: %s", e)
        
        # Generate trend analysis (if available)
        if HAS_TRENDS:
            try:
                trends = analyze_trends(results.get("results", []))
                results["trends"] = trends
            except Exception as e:
                logger.warning("Failed to generate trend analysis: %s", e)
        
        # Save to persistence (if enabled and available)
        if HAS_PERSISTENCE and os.environ.get("PERSISTENCE_ENABLED", "false").lower() == "true":
            try:
                # Extract user_id from JWT token if available
                auth_context = event.get("requestContext", {}).get("authorizer", {})
                user_id = auth_context.get("claims", {}).get("cognito:username", "anonymous")
                if not user_id:
                    user_id = "anonymous"
                save_results(user_id, results)
            except Exception as e:
                logger.warning("Failed to save results to persistence: %s", e)
        
        return _response(200, results)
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


def async_queue_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    """
    Handler for queuing large analyses asynchronously.
    
    This function is triggered when a user requests async processing
    for large volumes of comments (>250).
    """
    if not HAS_ASYNC:
        # Fall back to sync processing if async module not available
        return lambda_handler(event, context)
        
    try:
        payload = _decode_body(event)
        language_code, comments = validate_request(payload)
        
        # Extract user_id
        auth_context = event.get("requestContext", {}).get("authorizer", {})
        user_id = auth_context.get("claims", {}).get("cognito:username", "anonymous")
        if not user_id:
            user_id = "anonymous"
        
        # Queue for async processing
        result = queue_analysis(user_id, language_code, comments)
        
        if result.get("status") == "queued":
            return _response(202, {
                "status": "queued",
                "message": "Analysis queued for asynchronous processing",
                "messageId": result.get("messageId"),
                "queuedAt": result.get("queuedAt"),
            })
        else:
            # Fall back to sync processing
            return _process_sync(event, context)
    except ValidationError as error:
        return _response(error.status_code, {"error": str(error)})
    except Exception as e:
        logger.exception("Error in async queue handler.")
        return _response(500, {"error": "An error occurred while queuing analysis."})


def _process_sync(event: dict[str, Any], context: object) -> dict[str, Any]:
    """
    Process comments synchronously (default behavior).
    """
    try:
        payload = _decode_body(event)
        language_code, comments = validate_request(payload)
        sentiment_results, key_phrase_results = comprehend_service.analyze(
            comments, language_code
        )
        
        # Generate results
        results = map_results(comments, sentiment_results, key_phrase_results)
        
        # Send custom metrics
        try:
            summary = results.get("summary", {})
            total_sentiment = summary.get("positive", 0) + summary.get("negative", 0) + summary.get("neutral", 0) + summary.get("mixed", 0)
            if total_sentiment > 0:
                max_sentiment = max(summary.items(), key=lambda x: x[1])[0] if summary else "unknown"
                _send_custom_metrics(language_code, max_sentiment, len(comments))
        except Exception as e:
            logger.warning("Failed to send custom metrics: %s", e)
        
        # Generate intelligent insights (if available)
        if HAS_INSIGHTS:
            try:
                insights = extract_insights(results.get("results", []))
                results["insights"] = insights
            except Exception as e:
                logger.warning("Failed to generate insights: %s", e)
        
        # Generate trend analysis (if available)
        if HAS_TRENDS:
            try:
                trends = analyze_trends(results.get("results", []))
                results["trends"] = trends
            except Exception as e:
                logger.warning("Failed to generate trend analysis: %s", e)
        
        # Save to persistence (if enabled and available)
        if HAS_PERSISTENCE and os.environ.get("PERSISTENCE_ENABLED", "false").lower() == "true":
            try:
                auth_context = event.get("requestContext", {}).get("authorizer", {})
                user_id = auth_context.get("claims", {}).get("cognito:username", "anonymous")
                if not user_id:
                    user_id = "anonymous"
                save_results(user_id, results)
            except Exception as e:
                logger.warning("Failed to save results to persistence: %s", e)
        
        return _response(200, results)
