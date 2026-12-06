"""
Insights module - Provides intelligent analysis beyond sentiment classification.

This module extracts patterns, explanations, and actionable insights from
customer feedback using Amazon Comprehend's key phrases and sentiment scores.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def _phrase_text(phrase: Any) -> str:
    """Key phrases come from map_results as plain strings; accept legacy {"text": ...} objects too."""
    if isinstance(phrase, str):
        return phrase
    if isinstance(phrase, dict):
        return str(phrase.get("text", ""))
    return ""


def extract_insights(comments_with_results: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Extract intelligent insights from analyzed comments.

    Args:
        comments_with_results: List of comments with sentiment and key phrases

    Returns:
        Dictionary containing various insights:
        - patterns: Recurring themes and patterns
        - explanations: Contextual explanations for sentiment
        - highlights: Notable comments for review
        - recommendations: Actionable suggestions
    """
    insights = {
        "patterns": _extract_patterns(comments_with_results),
        "explanations": _generate_explanations(comments_with_results),
        "highlights": _select_highlights(comments_with_results),
        "recommendations": _generate_recommendations(comments_with_results),
    }

    logger.info("Generated %d insights categories", len(insights))
    return insights


def _extract_patterns(comments: list[dict[str, Any]]) -> dict[str, Any]:
    """Extract recurring patterns from key phrases."""
    phrase_counts: dict[str, dict[str, int]] = {}
    phrase_sentiments: dict[str, list[str]] = {}

    for item in comments:
        key_phrases = item.get("keyPhrases", [])
        sentiment = item.get("sentiment", "UNKNOWN")

        for phrase_obj in key_phrases:
            phrase = _phrase_text(phrase_obj)
            if not phrase:
                continue

            if phrase not in phrase_counts:
                phrase_counts[phrase] = {"total": 0, "positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
                phrase_sentiments[phrase] = []

            phrase_counts[phrase]["total"] += 1
            phrase_counts[phrase][sentiment.lower()] += 1
            phrase_sentiments[phrase].append(sentiment)

    # Sort phrases by frequency
    sorted_phrases = sorted(
        phrase_counts.items(),
        key=lambda x: x[1]["total"],
        reverse=True
    )[:20]

    # Analyze sentiment distribution per phrase
    pattern_analysis = []
    for phrase, counts in sorted_phrases:
        total = counts["total"]
        sentiment_dist = {
            "positive": round(counts["positive"] / total * 100, 1) if total > 0 else 0,
            "negative": round(counts["negative"] / total * 100, 1) if total > 0 else 0,
            "neutral": round(counts["neutral"] / total * 100, 1) if total > 0 else 0,
        }

        # Determine primary sentiment
        primary_sentiment = max(sentiment_dist.items(), key=lambda x: x[1])[0]

        pattern_analysis.append({
            "phrase": phrase,
            "frequency": total,
            "sentimentDistribution": sentiment_dist,
            "primarySentiment": primary_sentiment,
        })

    return {
        "totalUniquePhrases": len(sorted_phrases),
        "topPhrases": pattern_analysis[:10],
    }


def _generate_explanations(comments: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Generate contextual explanations for sentiment patterns."""
    explanations = []

    # Group comments by sentiment
    by_sentiment: dict[str, list[dict[str, Any]]] = {}
    for item in comments:
        sentiment = item.get("sentiment", "UNKNOWN")
        if sentiment not in by_sentiment:
            by_sentiment[sentiment] = []
        by_sentiment[sentiment].append(item)

    # Generate explanations for each sentiment
    if "POSITIVE" in by_sentiment:
        positive_phrases = _get_common_phrases(by_sentiment["POSITIVE"])
        if positive_phrases:
            explanations.append({
                "type": "positive",
                "description": "Customers appreciate specific features and services",
                "examples": positive_phrases[:3],
                "suggestion": "Continue investing in these areas"
            })

    if "NEGATIVE" in by_sentiment:
        negative_phrases = _get_common_phrases(by_sentiment["NEGATIVE"])
        if negative_phrases:
            explanations.append({
                "type": "negative",
                "description": "Customers highlight specific pain points",
                "examples": negative_phrases[:3],
                "suggestion": "Address these issues to improve satisfaction"
            })

    return explanations


def _get_common_phrases(comments: list[dict[str, Any]], min_frequency: int = 2) -> list[str]:
    """Get common phrases from a list of comments."""
    phrase_counts: dict[str, int] = {}
    for item in comments:
        for phrase_obj in item.get("keyPhrases", []):
            phrase = _phrase_text(phrase_obj)
            if phrase:
                phrase_counts[phrase] = phrase_counts.get(phrase, 0) + 1

    return [
        phrase for phrase, count in sorted(phrase_counts.items(), key=lambda x: x[1], reverse=True)
        if count >= min_frequency
    ][:5]


def _select_highlights(comments: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Select notable comments for review."""
    highlights = {
        "positive": [],
        "negative": [],
        "mixed": [],
        "neutral": [],
    }

    for item in comments:
        sentiment = item.get("sentiment", "UNKNOWN").lower()
        if sentiment in highlights and len(highlights[sentiment]) < 3:
            highlights[sentiment].append({
                "id": item.get("id"),
                "text": item.get("text", "")[:200] + "..." if len(item.get("text", "")) > 200 else item.get("text", ""),
                "sentimentScore": item.get("sentimentScore", {}),
                "keyPhrases": [_phrase_text(p) for p in item.get("keyPhrases", [])[:3]],
            })

    return highlights


def _generate_recommendations(comments: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Generate actionable recommendations based on analysis."""
    recommendations = []

    # Calculate sentiment distribution
    total = len(comments)
    if total == 0:
        return recommendations

    sentiment_counts = {}
    for item in comments:
        sentiment = item.get("sentiment", "UNKNOWN")
        sentiment_counts[sentiment] = sentiment_counts.get(sentiment, 0) + 1

    sentiment_percentages = {
        k: round(v / total * 100, 1)
        for k, v in sentiment_counts.items()
    }

    # Generate recommendations based on distribution
    if sentiment_percentages.get("NEGATIVE", 0) > 30:
        recommendations.append({
            "priority": "high",
            "category": "customer_satisfaction",
            "title": "High negative sentiment detected",
            "description": f"{sentiment_percentages['NEGATIVE']}% of feedback is negative. Focus on addressing common pain points.",
            "action": "Prioritize improvements in areas with most negative feedback"
        })

    if sentiment_percentages.get("POSITIVE", 0) > 50:
        recommendations.append({
            "priority": "medium",
            "category": "strengths",
            "title": "Strong positive sentiment",
            "description": f"{sentiment_percentages['POSITIVE']}% of feedback is positive. Identify what's working well.",
            "action": "Document and replicate successful practices"
        })

    if sentiment_percentages.get("MIXED", 0) > 15:
        recommendations.append({
            "priority": "medium",
            "category": "complex_issues",
            "title": "Mixed sentiment comments",
            "description": f"{sentiment_percentages['MIXED']}% of comments show mixed sentiment. These may need deeper analysis.",
            "action": "Review mixed sentiment comments for nuanced feedback"
        })

    # Add recommendation based on key phrases
    phrases = _extract_patterns(comments)
    if "topPhrases" in phrases:
        negative_phrases = [
            p for p in phrases["topPhrases"]
            if p.get("primarySentiment") == "negative"
        ][:3]
        if negative_phrases:
            recommendations.append({
                "priority": "high" if len(negative_phrases) > 2 else "medium",
                "category": "specific_issues",
                "title": "Frequently mentioned issues",
                "description": f"Common issues: {', '.join(p['phrase'] for p in negative_phrases)}",
                "action": "Create specific improvement plans for these issues"
            })

    return recommendations