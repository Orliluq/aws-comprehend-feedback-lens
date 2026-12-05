from collections.abc import Mapping, Sequence
from typing import Any

SENTIMENTS = ("POSITIVE", "NEGATIVE", "NEUTRAL", "MIXED")
SCORE_KEYS = ("Positive", "Negative", "Neutral", "Mixed")


def map_results(
    comments: Sequence[Mapping[str, str]],
    sentiment_results: Mapping[int, Mapping[str, Any]],
    key_phrase_results: Mapping[int, Mapping[str, Any]],
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    summary = {
        "total": len(comments),
        "positive": 0,
        "negative": 0,
        "neutral": 0,
        "mixed": 0,
    }

    for index, comment in enumerate(comments):
        sentiment_result = sentiment_results[index]
        phrase_result = key_phrase_results[index]
        sentiment = sentiment_result.get("Sentiment")
        raw_scores = sentiment_result.get("SentimentScore")
        if sentiment not in SENTIMENTS or not isinstance(raw_scores, Mapping):
            raise ValueError("Amazon Comprehend returned an invalid sentiment result.")

        scores: dict[str, float] = {}
        for key in SCORE_KEYS:
            score = raw_scores.get(key)
            if not isinstance(score, (int, float)):
                raise ValueError("Amazon Comprehend returned an invalid sentiment score.")
            scores[key] = float(score)

        raw_phrases = phrase_result.get("KeyPhrases")
        if not isinstance(raw_phrases, list):
            raise ValueError("Amazon Comprehend returned invalid key phrases.")
        key_phrases = [
            phrase["Text"]
            for phrase in raw_phrases
            if isinstance(phrase, Mapping) and isinstance(phrase.get("Text"), str)
        ]

        result: dict[str, Any] = {
            "text": comment["text"],
            "sentiment": sentiment,
            "sentimentScore": scores,
            "keyPhrases": key_phrases,
        }
        if "id" in comment:
            result["id"] = comment["id"]
        results.append(result)
        summary[sentiment.lower()] += 1

    return {"results": results, "summary": summary}
