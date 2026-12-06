import unittest

from src.handler import _get_user_id


class UserIdTests(unittest.TestCase):
    def test_reads_http_api_jwt_claims(self) -> None:
        event = {"requestContext": {"authorizer": {"jwt": {"claims": {"sub": "user-123"}}}}}
        self.assertEqual(_get_user_id(event), "user-123")

    def test_reads_rest_api_claims(self) -> None:
        event = {"requestContext": {"authorizer": {"claims": {"cognito:username": "ana"}}}}
        self.assertEqual(_get_user_id(event), "ana")

    def test_defaults_to_anonymous(self) -> None:
        self.assertEqual(_get_user_id({}), "anonymous")


if __name__ == "__main__":
    unittest.main()
