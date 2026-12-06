"""
Workspaces module - Multi-user workspace support with data isolation.

This module provides workspace functionality for multi-user scenarios,
allowing users to organize and isolate their feedback analyses.
"""

import json
import logging
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def should_use_workspaces() -> bool:
    """Check if workspace support is enabled."""
    return os.environ.get("WORKSPACES_ENABLED", "false").lower() == "true"


def create_workspace(user_id: str, workspace_name: str, description: str | None = None) -> dict[str, Any]:
    """
    Create a new workspace for a user.

    Args:
        user_id: Identifier for the user
        workspace_name: Name of the workspace
        description: Optional description

    Returns:
        Created workspace details
    """
    if not should_use_workspaces():
        logger.debug("Workspaces are disabled")
        return {
            "workspaceId": "default",
            "workspaceName": "default",
            "userId": user_id,
            "createdAt": datetime.now().isoformat(),
        }

    try:
        import boto3
        dynamodb = boto3.resource("dynamodb")
        table_name = os.environ.get("WORKSPACES_TABLE_NAME")
        if not table_name:
            logger.warning("WORKSPACES_TABLE_NAME not set")
            return _create_default_workspace(user_id, workspace_name, description)

        table = dynamodb.resource("dynamodb").Table(table_name)

        workspace_id = f"{user_id}#{workspace_name.lower().replace(' ', '-')}"

        table.put_item(
            Item={
                "PK": f"USER#{user_id}",
                "SK": f"WORKSPACE#{workspace_id}",
                "workspaceId": workspace_id,
                "workspaceName": workspace_name,
                "userId": user_id,
                "description": description,
                "createdAt": datetime.now().isoformat(),
                "lastAnalyzed": None,
                "totalAnalyses": 0,
                "isDefault": workspace_name.lower() == "default",
            }
        )

        logger.info("Created workspace %s for user %s", workspace_id, user_id)
        return {
            "workspaceId": workspace_id,
            "workspaceName": workspace_name,
            "userId": user_id,
            "description": description,
            "createdAt": datetime.now().isoformat(),
            "totalAnalyses": 0,
        }

    except Exception as e:
        logger.error("Failed to create workspace: %s", e)
        return _create_default_workspace(user_id, workspace_name, description)


def get_user_workspaces(user_id: str) -> list[dict[str, Any]]:
    """
    Get all workspaces for a user.

    Args:
        user_id: Identifier for the user

    Returns:
        List of workspace details
    """
    if not should_use_workspaces():
        logger.debug("Workspaces are disabled")
        return [_create_default_workspace(user_id, "default")]

    try:
        import boto3
        dynamodb = boto3.resource("dynamodb")
        table_name = os.environ.get("WORKSPACES_TABLE_NAME")
        if not table_name:
            logger.warning("WORKSPACES_TABLE_NAME not set")
            return [_create_default_workspace(user_id, "default")]

        table = dynamodb.resource("dynamodb").Table(table_name)

        response = table.query(
            KeyConditionExpression="PK = :pk",
            ExpressionAttributeValues={":pk": f"USER#{user_id}"},
            FilterExpression="begins_with(SK, :prefix)",
            ExpressionAttributeValues={":prefix": "WORKSPACE#"}
        )

        workspaces = []
        for item in response.get("Items", []):
            workspaces.append({
                "workspaceId": item.get("workspaceId"),
                "workspaceName": item.get("workspaceName"),
                "description": item.get("description"),
                "createdAt": item.get("createdAt"),
                "lastAnalyzed": item.get("lastAnalyzed"),
                "totalAnalyses": item.get("totalAnalyses", 0),
                "isDefault": item.get("isDefault", False),
            })

        # Ensure at least default workspace exists
        if not workspaces:
            workspaces.append(_create_default_workspace(user_id, "default"))

        return workspaces

    except Exception as e:
        logger.error("Failed to get user workspaces: %s", e)
        return [_create_default_workspace(user_id, "default")]


def get_workspace(user_id: str, workspace_id: str) -> dict[str, Any] | None:
    """
    Get a specific workspace.

    Args:
        user_id: Identifier for the user
        workspace_id: Identifier for the workspace

    Returns:
        Workspace details or None if not found
    """
    if not should_use_workspaces():
        if workspace_id == "default":
            return _create_default_workspace(user_id, "default")
        return None

    try:
        import boto3
        dynamodb = boto3.resource("dynamodb")
        table_name = os.environ.get("WORKSPACES_TABLE_NAME")
        if not table_name:
            logger.warning("WORKSPACES_TABLE_NAME not set")
            return _create_default_workspace(user_id, "default") if workspace_id == "default" else None

        table = dynamodb.resource("dynamodb").Table(table_name)

        response = table.get_item(
            Key={
                "PK": f"USER#{user_id}",
                "SK": f"WORKSPACE#{workspace_id}",
            }
        )

        item = response.get("Item")
        if not item:
            return None

        return {
            "workspaceId": item.get("workspaceId"),
            "workspaceName": item.get("workspaceName"),
            "description": item.get("description"),
            "createdAt": item.get("createdAt"),
            "lastAnalyzed": item.get("lastAnalyzed"),
            "totalAnalyses": item.get("totalAnalyses", 0),
            "isDefault": item.get("isDefault", False),
        }

    except Exception as e:
        logger.error("Failed to get workspace: %s", e)
        return None


def update_workspace_analytics(
    user_id: str,
    workspace_id: str,
    sentiment_summary: dict[str, int]
) -> dict[str, Any] | None:
    """
    Update workspace analytics after an analysis.

    Args:
        user_id: Identifier for the user
        workspace_id: Identifier for the workspace
        sentiment_summary: Summary of sentiment counts

    Returns:
        Updated workspace details
    """
    if not should_use_workspaces():
        return _create_default_workspace(user_id, "default")

    try:
        import boto3
        dynamodb = boto3.resource("dynamodb")
        table_name = os.environ.get("WORKSPACES_TABLE_NAME")
        if not table_name:
            logger.warning("WORKSPACES_TABLE_NAME not set")
            return None

        table = dynamodb.resource("dynamodb").Table(table_name)

        total = sum(sentiment_summary.values())

        table.update_item(
            Key={
                "PK": f"USER#{user_id}",
                "SK": f"WORKSPACE#{workspace_id}",
            },
            UpdateExpression="SET lastAnalyzed = :ts, "
                             "totalAnalyses = if_not_exists(totalAnalyses, :zero) + :inc",
            ExpressionAttributeValues={
                ":ts": datetime.now().isoformat(),
                ":inc": 1,
                ":zero": 0,
            },
            ReturnValues="ALL_NEW"
        )

        return get_workspace(user_id, workspace_id)

    except Exception as e:
        logger.error("Failed to update workspace analytics: %s", e)
        return None


def _create_default_workspace(user_id: str, workspace_name: str, description: str | None = None) -> dict[str, Any]:
    """Create a default workspace structure."""
    return {
        "workspaceId": "default",
        "workspaceName": workspace_name,
        "userId": user_id,
        "description": description,
        "createdAt": datetime.now().isoformat(),
        "isDefault": True,
    }