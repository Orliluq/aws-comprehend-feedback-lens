from collections.abc import Mapping, Sequence
from typing import Any

import boto3

from .chunking import chunks


class ComprehendProcessingError(RuntimeError):
    """Raised when Comprehend returns an error for one or more documents."""


class ComprehendService:
    def __init__(self, client: Any | None = None) -> None:
        self._client = client

    def analyze(
        self, comments: Sequence[Mapping[str, str]], language_code: str
    ) -> tuple[dict[int, Mapping[str, Any]], dict[int, Mapping[str, Any]]]:
        if self._client is None:
            self._client = boto3.client("comprehend")

        sentiment_results = self._run_batches(
            comments,
            language_code,
            operation="batch_detect_sentiment",
            result_key="ResultList",
        )
        key_phrase_results = self._run_batches(
            comments,
            language_code,
            operation="batch_detect_key_phrases",
            result_key="ResultList",
        )
        return sentiment_results, key_phrase_results

    def _run_batches(
        self,
        comments: Sequence[Mapping[str, str]],
        language_code: str,
        operation: str,
        result_key: str,
    ) -> dict[int, Mapping[str, Any]]:
        client_method = getattr(self._client, operation)
        results: dict[int, Mapping[str, Any]] = {}
        offset = 0

        for batch in chunks(comments):
            response = client_method(
                TextList=[comment["text"] for comment in batch],
                LanguageCode=language_code,
            )
            errors = response.get("ErrorList", [])
            if errors:
                failed_indexes = [
                    offset + item.get("Index", -1)
                    for item in errors
                    if isinstance(item, Mapping)
                ]
                raise ComprehendProcessingError(
                    f"Amazon Comprehend failed for comment indexes "
                    f"{failed_indexes} during {operation}."
                )

            batch_results = response.get(result_key, [])
            if not isinstance(batch_results, list):
                raise ComprehendProcessingError(
                    f"Amazon Comprehend returned an invalid {result_key} response."
                )

            for result in batch_results:
                if not isinstance(result, Mapping):
                    raise ComprehendProcessingError(
                        "Amazon Comprehend returned an invalid document result."
                    )
                local_index = result.get("Index")
                if (
                    not isinstance(local_index, int)
                    or local_index < 0
                    or local_index >= len(batch)
                ):
                    raise ComprehendProcessingError(
                        "Amazon Comprehend returned an out-of-range document index."
                    )
                absolute_index = offset + local_index
                if absolute_index in results:
                    raise ComprehendProcessingError(
                        "Amazon Comprehend returned a duplicate document index."
                    )
                results[absolute_index] = result

            offset += len(batch)

        expected_indexes = set(range(len(comments)))
        if results.keys() != expected_indexes:
            raise ComprehendProcessingError(
                "Amazon Comprehend did not return a result for every comment."
            )
        return results
