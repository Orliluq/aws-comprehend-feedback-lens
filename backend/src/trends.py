"""
Trends module - Identifies recurring themes and changes in customer perception.

This module analyzes comment history to identify trends over time, such as
changing sentiment, emerging topics, and shifts in customer perception.
"""

import logging
from datetime import datetime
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


def analyze_trends(comments_with_results: list[dict[str, Any]], time_window_hours: int = 24) -> dict[str, Any]:
    """
    Analyze trends in customer feedback.

    Args:
        comments_with_results: List of comments with analysis results
        time_window_hours: Time window to analyze (default: 24 hours)

    Returns:
        Dictionary containing trend analysis:
        - sentiment_trends: Changes in sentiment over time
        - emerging_themes: New topics appearing in feedback
        - shifting_perception: Changes in how topics are perceived
        - recommendations: Actions based on trend analysis
    """
    trends = {
        "sentiment_trends": _analyze_sentiment_trends(comments_with_results),
        "emerging_themes": _identify_emerging_themes(comments_with_results),
        "shifting_perception": _detect_shifting_perception(comments_with_results),
        "recommendations": _generate_trend_recommendations(comments_with_results),
    }

    logger.info("Generated trend analysis")
    return trends


def _analyze_sentiment_trends(comments: list[dict[str, Any]]) -> dict[str, Any]:
    """Analyze sentiment trends over time."""
    if not comments:
        return {"overview": "No comments to analyze"}

    # Group by time buckets (hourly)
    hourly_sentiment: dict[str, dict[str, int]] = {}
    for item in comments:
        timestamp = item.get("timestamp", datetime.now().isoformat())
        if isinstance(timestamp, str):
            try:
                dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            except ValueError:
                dt = datetime.now()
        else:
            dt = datetime.now()

        hour_key = dt.strftime("%Y-%m-%d %H:00")
        sentiment = item.get("sentiment", "UNKNOWN")

        if hour_key not in hourly_sentiment:
            hourly_sentiment[hour_key] = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0, "MIXED": 0}

        hourly_sentiment[hour_key][sentiment] += 1

    # Calculate daily trends
    sorted_hours = sorted(hourly_sentiment.keys())
    trends_data = []

    for hour in sorted_hours:
        counts = hourly_sentiment[hour]
        total = sum(counts.values())
        if total > 0:
            positive_pct = counts["POSITIVE"] / total * 100
            negative_pct = counts["NEGATIVE"] / total * 100

            trends_data.append({
                "hour": hour,
                "totalComments": total,
                "positivePercentage": round(positive_pct, 1),
                "negativePercentage": round(negative_pct, 1),
                "sentimentDistribution": counts,
            })

    # Calculate overall trend
    if len(trends_data) >= 2:
        first_half = trends_data[:len(trends_data)//2]
        last_half = trends_data[len(trends_data)//2:]

        first_avg_pos = sum(d["positivePercentage"] for d in first_half) / len(first_half)
        last_avg_pos = sum(d["positivePercentage"] for d in last_half) / len(last_half)

        trend_direction = "improving" if last_avg_pos > first_avg_pos else "declining"
        trend_change = round(last_avg_pos - first_avg_pos, 1)
    else:
        trend_direction = "stable"
        trend_change = 0.0

    return {
        "timeRange": {
            "start": sorted_hours[0] if sorted_hours else None,
            "end": sorted_hours[-1] if sorted_hours else None,
        },
        "hourlyData": trends_data,
        "overallTrend": {
            "direction": trend_direction,
            "changePercentage": trend_change,
        },
    }


def _identify_emerging_themes(comments: list[dict[str, Any]], min_frequency: int = 3) -> list[dict[str, Any]]:
    """Identify emerging themes in recent feedback."""
    phrase_counts: dict[str, dict[str, Any]] = {}

    for item in comments:
        key_phrases = item.get("keyPhrases", [])
        sentiment = item.get("sentiment", "UNKNOWN")

        for phrase_obj in key_phrases:
            phrase = _phrase_text(phrase_obj)
            if not phrase:
                continue

            if phrase not in phrase_counts:
                phrase_counts[phrase] = {
                    "total": 0,
                    "positive": 0,
                    "negative": 0,
                    "lastSeen": item.get("timestamp", ""),
                }

            phrase_counts[phrase]["total"] += 1
            if sentiment in ("POSITIVE", "NEGATIVE"):
                phrase_counts[phrase][sentiment.lower()] += 1

    # Find themes with increasing frequency
    emerging = []
    for phrase, counts in phrase_counts.items():
        if counts["total"] >= min_frequency:
            sentiment_score = (counts["positive"] - counts["negative"]) / max(1, counts["total"])
            emerging.append({
                "theme": phrase,
                "frequency": counts["total"],
                "sentimentScore": round(sentiment_score, 2),
                "positivePercentage": round(counts["positive"] / max(1, counts["total"]) * 100, 1),
                "negativePercentage": round(counts["negative"] / max(1, counts["total"]) * 100, 1),
            })

    # Sort by frequency
    emerging.sort(key=lambda x: x["frequency"], reverse=True)

    return emerging[:10]


def _detect_shifting_perception(comments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect topics whose perception is changing over time."""
    phrase_sentiments: dict[str, list[dict[str, Any]]] = {}

    for item in comments:
        key_phrases = item.get("keyPhrases", [])
        sentiment = item.get("sentiment", "UNKNOWN")
        timestamp = item.get("timestamp", "")

        for phrase_obj in key_phrases:
            phrase = _phrase_text(phrase_obj)
            if not phrase:
                continue

            if phrase not in phrase_sentiments:
                phrase_sentiments[phrase] = []

            phrase_sentiments[phrase].append({
                "sentiment": sentiment,
                "timestamp": timestamp,
            })

    shifting = []
    for phrase, sentiment_list in phrase_sentiments.items():
        if len(sentiment_list) < 3:
            continue

        # Split into early and late periods
        mid = len(sentiment_list) // 2
        early = sentiment_list[:mid]
        late = sentiment_list[mid:]

        early_pos = sum(1 for s in early if s["sentiment"] == "POSITIVE") / len(early)
        late_pos = sum(1 for s in late if s["sentiment"] == "POSITIVE") / len(late)

        change = late_pos - early_pos
        if abs(change) > 0.2:  # Significant change
            shifting.append({
                "topic": phrase,
                "earlySentiment": round(early_pos * 100, 1),
                "lateSentiment": round(late_pos * 100, 1),
                "change": round(change * 100, 1),
                "direction": "improving" if change > 0 else "declining",
            })

    shifting.sort(key=lambda x: abs(x["change"]), reverse=True)

    return shifting[:5]


def _generate_trend_recommendations(comments: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Generate recommendations based on trend analysis."""
    recommendations = []

    trends = _analyze_sentiment_trends(comments)
    if "overallTrend" in trends:
        trend = trends["overallTrend"]
        if trend.get("direction") == "declining" and trend.get("changePercentage", 0) < -10:
            recommendations.append({
                "priority": "high",
                "category": "sentiment_trend",
                "title": "Negative sentiment trend detected",
                "description": f"Sentiment is declining by {abs(trend['changePercentage'])}% over the analysis period.",
                "action": "Investigate recent changes that may be causing dissatisfaction"
            })
        elif trend.get("direction") == "improving" and trend.get("changePercentage", 0) > 10:
            recommendations.append({
                "priority": "medium",
                "category": "sentiment_trend",
                "title": "Positive sentiment trend detected",
                "description": f"Sentiment is improving by {trend['changePercentage']}% over the analysis period.",
                "action": "Identify successful initiatives and continue scaling them"
            })

    emerging = _identify_emerging_themes(comments, min_frequency=2)
    if emerging:
        new_issues = [t for t in emerging if t["sentimentScore"] < -0.3]
        if new_issues:
            recommendations.append({
                "priority": "high",
                "category": "emerging_themes",
                "title": "New concerns emerging",
                "description": f"New topics appearing in feedback: {', '.join(t['theme'] for t in new_issues[:3])}",
                "action": "Monitor these topics closely and gather more context"
            })

    shifting = _detect_shifting_perception(comments)
    if shifting:
        declining = [t for t in shifting if t["direction"] == "declining"]
        if declining:
            recommendations.append({
                "priority": "high",
                "category": "shifting_perception",
                "title": "Perception declining on key topics",
                "description": f"Topics with declining perception: {', '.join(t['topic'] for t in declining[:3])}",
                "action": "Address these issues before they become wider problems"
            })

    return recommendations