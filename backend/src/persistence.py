"""
Persistence module - Optional storage for results and history.

This module provides optional persistence of analysis results to S3.
It can be enabled/disabled via environment variable PERSISTENCE_ENABLED.
"""

import json
import logging
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def should_persist() -> bool:
    """Check if persistence is enabled."""
    return os.environ.get("PERSISTENCE_ENABLED", "false").lower() == "true"


def save_results(user_id: str, results: dict[str, Any]) -> str | None:
    """
    Save analysis results to S3 for historical tracking.

    Args:
        user_id: Identifier for the user/workspace
        results: Analysis results to persist

    Returns:
        S3 key where results were saved, or None if persistence is disabled
    """
    if not should_persist():
        logger.debug("Persistence is disabled")
        return None

    try:
        import boto3
        s3 = boto3.client("s3")

        bucket_name = os.environ.get("RESULTS_BUCKET_NAME")
        if not bucket_name:
            logger.warning("RESULTS_BUCKET_NAME environment variable not set")
            return None

        # Generate S3 key
        timestamp = datetime.now()
        s3_key = f"results/{user_id}/{timestamp.strftime('%Y/%m/%d/%H%M%S')}.json"

        # Prepare data for storage
        payload = {
            "userId": user_id,
            "timestamp": timestamp.isoformat(),
            "results": results.get("results", []),
            "summary": results.get("summary", {}),
            "insights": results.get("insights", {}),
            "trends": results.get("trends", {}),
        }

        # Upload to S3
        s3.put_object(
            Bucket=bucket_name,
            Key=s3_key,
            Body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            ContentType="application/json",
        )

        logger.info("Results saved to s3://%s/%s", bucket_name, s3_key)
        return s3_key

    except Exception as e:
        logger.error("Failed to save results to S3: %s", e)
        return None


def get_user_history(user_id: str, limit: int = 10) -> list[dict[str, Any]]:
    """
    Get historical analysis results for a user.

    Args:
        user_id: Identifier for the user/workspace
        limit: Maximum number of results to return

    Returns:
        List of historical analysis summaries
    """
    if not should_persist():
        logger.debug("Persistence is disabled")
        return []

    try:
        import boto3
        s3 = boto3.client("s3")

        bucket_name = os.environ.get("RESULTS_BUCKET_NAME")
        if not bucket_name:
            logger.warning("RESULTS_BUCKET_NAME environment variable not set")
            return []

        # List objects for this user
        prefix = f"results/{user_id}/"
        response = s3.list_objects_v2(Bucket=bucket_name, Prefix=prefix)

        if "Contents" not in response:
            return []

        # Get most recent results
        objects = sorted(
            response["Contents"],
            key=lambda x: x["LastModified"],
            reverse=True
        )[:limit]

        history = []
        for obj in objects:
            # Get object metadata only
            history.append({
                "s3Key": obj["Key"],
                "timestamp": obj["LastModified"].isoformat(),
                "size": obj["Size"],
            })

        return history

    except Exception as e:
        logger.error("Failed to get user history: %s", e)
        return []


def get_result_details(s3_key: str) -> dict[str, Any] | None:
    """
    Get detailed results from a specific analysis.

    Args:
        s3_key: S3 key of the result file

    Returns:
        Full analysis results, or None if not found
    """
    if not should_persist():
        logger.debug("Persistence is disabled")
        return None

    try:
        import boto3
        s3 = boto3.client("s3")

        bucket_name = os.environ.get("RESULTS_BUCKET_NAME")
        if not bucket_name:
            logger.warning("RESULTS_BUCKET_NAME environment variable not set")
            return None

        response = s3.get_object(Bucket=bucket_name, Key=s3_key)
        body = response["Body"].read()
        return json.loads(body.decode("utf-8"))

    except Exception as e:
        logger.error("Failed to get result details: %s", e)
        return None