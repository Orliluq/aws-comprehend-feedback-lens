import os
import unittest
from unittest.mock import MagicMock, patch

from src import workspaces


class WorkspacesTests(unittest.TestCase):
    def test_get_user_workspaces_queries_table_with_merged_values(self) -> None:
        table = MagicMock()
        table.query.return_value = {
            "Items": [{"workspaceId": "ws-1", "workspaceName": "Equipo"}]
        }
        resource = MagicMock()
        resource.Table.return_value = table

        env = {"WORKSPACES_ENABLED": "true", "WORKSPACES_TABLE_NAME": "workspaces"}
        with patch.dict(os.environ, env), patch("boto3.resource", return_value=resource):
            result = workspaces.get_user_workspaces("user-1")

        resource.Table.assert_called_once_with("workspaces")
        kwargs = table.query.call_args.kwargs
        self.assertEqual(
            kwargs["ExpressionAttributeValues"],
            {":pk": "USER#user-1", ":prefix": "WORKSPACE#"},
        )
        self.assertEqual(result[0]["workspaceId"], "ws-1")

    def test_returns_default_workspace_when_disabled(self) -> None:
        with patch.dict(os.environ, {"WORKSPACES_ENABLED": "false"}):
            result = workspaces.get_user_workspaces("user-1")

        self.assertEqual(result[0]["workspaceId"], "default")


if __name__ == "__main__":
    unittest.main()
