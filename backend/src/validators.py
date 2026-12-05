from collections.abc import Mapping

SUPPORTED_LANGUAGES = frozenset({"en", "es", "pt"})
MAX_TEXT_BYTES = 5000
MAX_COMMENTS = 250
MAX_ID_LENGTH = 128


class ValidationError(ValueError):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _validate_comment(raw_comment: object, position: int) -> dict[str, str]:
    if not isinstance(raw_comment, Mapping):
        raise ValidationError(f"Comment {position} must be an object.")

    text = raw_comment.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValidationError(f"Comment {position} must have non-empty text.")
    if len(text.encode("utf-8")) > MAX_TEXT_BYTES:
        raise ValidationError(
            f"Comment {position} exceeds the {MAX_TEXT_BYTES}-byte limit."
        )

    comment = {"text": text.strip()}
    comment_id = raw_comment.get("id")
    if comment_id is not None:
        if not isinstance(comment_id, str) or len(comment_id) > MAX_ID_LENGTH:
            raise ValidationError(
                f"Comment {position} id must be a string of at most "
                f"{MAX_ID_LENGTH} characters."
            )
        comment["id"] = comment_id
    return comment


def validate_request(payload: object) -> tuple[str, list[dict[str, str]]]:
    if not isinstance(payload, Mapping):
        raise ValidationError("The request body must be a JSON object.")

    language_code = payload.get("languageCode")
    if not isinstance(language_code, str) or language_code not in SUPPORTED_LANGUAGES:
        raise ValidationError("languageCode must be one of: en, es, pt.")

    raw_comments = payload.get("comments")
    if not isinstance(raw_comments, list) or not raw_comments:
        raise ValidationError("comments must be a non-empty array.")
    if len(raw_comments) > MAX_COMMENTS:
        raise ValidationError(
            f"A request can contain at most {MAX_COMMENTS} comments.",
            status_code=413,
        )

    return language_code, [
        _validate_comment(comment, position)
        for position, comment in enumerate(raw_comments, start=1)
    ]
