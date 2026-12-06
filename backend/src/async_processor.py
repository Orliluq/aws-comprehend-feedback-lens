"""
Async processor module - Asynchronous comment processing for large volumes.

This module provides asynchronous processing of comments using SQS and Lambda
to handle large volumes of feedback efficiently.
"""

import json
import logging
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def should_use_async() -> bool:
    """Check if async processing is enabled."""
    return os.environ.get("ASYNC_PROCESSING_ENABLED", "false").lower() == "true"


def queue_analysis(user_id: str, language_code: str, comments: list[dict[str, str]]) -> dict[str, Any]:
    """
    Queue a comment analysis for asynchronous processing.

    Args:
        user_id: Identifier for the user
        language_code: Language code (en, es, pt)
        comments: List of comments to analyze

    Returns:
        Queue result with status and message ID
    """
    if not should_use_async():
        logger.debug("Async processing is disabled")
        return {
            "status": "sync_fallback",
            "message": "Async processing not enabled, falling back to sync",
        }

    try:
        import boto3
        sqs = boto3.client("sqs")

        queue_url = os.environ.get("ANALYSIS_QUEUE_URL")
        if not queue_url:
            logger.warning("ANALYSIS_QUEUE_URL not set")
            return {
                "status": "error",
                "message": "Analysis queue URL not configured",
            }

        # Prepare message
        message = {
            "userId": user_id,
            "languageCode": language_code,
            "comments": comments,
            "queuedAt": datetime.now().isoformat(),
            "priority": "normal",  # Can be "normal" or "high"
        }

        # Send to SQS
        response = sqs.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps(message, ensure_ascii=False),
            MessageGroupId=f"{user_id}-analysis",  # For FIFO queue
            MessageDeduplicationId=f"{user_id}-{datetime.now().isoformat()}",
        )

        logger.info("Queued analysis for user %s with message ID %s", user_id, response.get("MessageId"))

        return {
            "status": "queued",
            "messageId": response.get("MessageId"),
            "queuedAt": message["queuedAt"],
            "commentCount": len(comments),
        }

    except Exception as e:
        logger.error("Failed to queue analysis: %s", e)
        return {
            "status": "error",
            "message": str(e),
        }


def process_async_event(event: dict[str, Any]) -> dict[str, Any]:
    """
    Process an async analysis event from SQS.

    This function is designed to be the entry point for the async processor Lambda.

    Args:
        event: SQS event with message data

    Returns:
        Processing result
    """
    import base64
    import json

    from botocore.exceptions import ClientError

    from .comprehend_service import ComprehendProcessingError, ComprehendService
    from .insights import extract_insights
    from .persistence import save_results
    from .response_mapper import map_results
    from .trends import analyze_trends

    comprehend_service = ComprehendService()

    results = []
    for record in event.get("Records", []):
        try:
            body = record.get("body", {})
            if isinstance(body, str):
                message = json.loads(body)
            else:
                message = body

            user_id = message.get("userId")
            language_code = message.get("languageCode")
            comments = message.get("comments", [])

            # Perform analysis
            sentiment_results, key_phrase_results = comprehend_service.analyze(
                comments, language_code
            )

            # Generate results
            analysis_results = map_results(comments, sentiment_results, key_phrase_results)

            # Generate insights and trends
            try:
                insights = extract_insights(analysis_results.get("results", []))
                analysis_results["insights"] = insights
            except Exception as e:
                logger.warning("Failed to generate insights: %s", e)

            try:
                trends = analyze_trends(analysis_results.get("results", []))
                analysis_results["trends"] = trends
            except Exception as e:
                logger.warning("Failed to generate trends: %s", e)

            # Save to persistence
            try:
                save_results(user_id, analysis_results)
            except Exception as e:
                logger.warning("Failed to save results: %s", e)

            results.append({
                "status": "success",
                "userId": user_id,
                "commentCount": len(comments),
                "analysisId": record.get("messageId"),
            })

        except Exception as e:
            logger.error("Error processing async event: %s", e)
            results.append({
                "status": "error",
                "message": str(e),
            })

    return {
        "processed": len(results),
        "success": sum(1 for r in results if r["status"] == "success"),
        "errors": sum(1 for r in results if r["status"] == "error"),
        "results": results,
    }


def get_queue_status() -> dict[str, Any]:
    """
    Get status of the analysis queue.

    Returns:
        Queue status information
    """
    if not should_use_async():
        return {"status": "async_disabled"}

    try:
        import boto3
        sqs = boto3.client("sqs")

        queue_url = os.environ.get("ANALYSIS_QUEUE_URL")
        if not queue_url:
            return {"status": "queue_not_configured"}

        # Get queue attributes
        response = sqs.get_queue_attributes(
            QueueUrl=queue_url,
            AttributeNames=[
                "ApproximateNumberOfMessages",
                "ApproximateNumberOfMessagesNotVisible",
                "ApproximateNumberOfMessagesDelayed",
                "CreatedTimestamp",
            ],
        )

        attributes = response.get("Attributes", {})

        return {
            "status": "active",
            "queueUrl": queue_url,
            "approximateNumberOfMessages": int(attributes.get("ApproximateNumberOfMessages", 0)),
            "approximateNumberOfMessagesNotVisible": int(attributes.get("ApproximateNumberOfMessagesNotVisible", 0)),
            "approximateNumberOfMessagesDelayed": int(attributes.get("ApproximateNumberOfMessagesDelayed", 0)),
            "createdTimestamp": int(attributes.get("CreatedTimestamp", 0)),
        }

    except Exception as e:
        logger.error("Failed to get queue status: %s", e)
        return {"status": "error", "message": str(e)}