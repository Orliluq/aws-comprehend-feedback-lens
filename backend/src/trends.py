"""
Trends module - Identifies recurring themes and changes in customer perception.

This module analyzes comment history to identify trends over time, such as
changing sentiment, emerging topics, and shifts in customer perception.
"""

import logging
from datetime import datetime, timezone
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


def _parse_timestamp(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp into a naive UTC datetime, or return None if missing/invalid."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None

    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _split_periods(items: list[tuple[datetime, Any]]) -> tuple[list[Any], list[Any]] | None:
    """Split timestamped items into early and late periods by actual time midpoint."""
    if len(items) < 2:
        return None

    min_dt = min(dt for dt, _ in items)
    max_dt = max(dt for dt, _ in items)
    if min_dt == max_dt:
        return None

    mid_dt = min_dt + (max_dt - min_dt) / 2
    early = [payload for dt, payload in items if dt <= mid_dt]
    late = [payload for dt, payload in items if dt > mid_dt]
    if not early or not late:
        return None

    return early, late


def analyze_trends(comments_with_results: list[dict[str, Any]], time_window_hours: int = 24) -> dict[str, Any]:
    """
    Analyze trends in customer feedback.

    Args:
        comments_with_results: List of comments with analysis results
        time_window_hours: Time window to analyze (default: 24 hours)

    Returns:
        Dictionary containing trend analysis:
        - sentiment_trends: Changes in sentiment over time (requires valid timestamps)
        - recurring_themes: Descriptive topic frequencies across the batch
        - emerging_themes: Topics growing in frequency across real time periods
        - shifting_perception: Changes in how topics are perceived across real time periods
        - recommendations: Actions based on trend analysis
    """
    sentiment_trends = _analyze_sentiment_trends(comments_with_results)
    recurring_themes = _identify_recurring_themes(comments_with_results)
    emerging_themes = _identify_emerging_themes(comments_with_results)
    shifting_perception = _detect_shifting_perception(comments_with_results)
    recommendations = _generate_trend_recommendations(
        comments_with_results,
        sentiment_trends=sentiment_trends,
        shifting_perception=shifting_perception,
    )

    trends = {
        "sentiment_trends": sentiment_trends,
        "recurring_themes": recurring_themes,
        "emerging_themes": emerging_themes,
        "shifting_perception": shifting_perception,
        "recommendations": recommendations,
    }

    logger.info("Generated trend analysis")
    return trends


def _analyze_sentiment_trends(comments: list[dict[str, Any]]) -> dict[str, Any]:
    """Analyze sentiment trends over time using valid timestamps."""
    if not comments:
        return {"overview": "No comments to analyze"}

    # Group by time buckets (hourly) only for comments with valid timestamps
    hourly_sentiment: dict[str, dict[str, int]] = {}
    for item in comments:
        dt = _parse_timestamp(item.get("timestamp"))
        if dt is None:
            continue

        hour_key = dt.strftime("%Y-%m-%d %H:00")
        sentiment = item.get("sentiment", "UNKNOWN")

        if hour_key not in hourly_sentiment:
            hourly_sentiment[hour_key] = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0, "MIXED": 0}

        if sentiment in hourly_sentiment[hour_key]:
            hourly_sentiment[hour_key][sentiment] += 1

    if not hourly_sentiment:
        return {
            "timeRange": {"start": None, "end": None},
            "hourlyData": [],
            "overallTrend": {
                "direction": "insufficient_data",
                "changePercentage": 0.0,
            },
        }

    # Calculate hourly trends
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
        first_half = trends_data[: len(trends_data) // 2]
        last_half = trends_data[len(trends_data) // 2 :]

        first_avg_pos = sum(d["positivePercentage"] for d in first_half) / len(first_half)
        last_avg_pos = sum(d["positivePercentage"] for d in last_half) / len(last_half)
        diff = last_avg_pos - first_avg_pos

        if diff > 0:
            trend_direction = "improving"
        elif diff < 0:
            trend_direction = "declining"
        else:
            trend_direction = "stable"
        trend_change = round(diff, 1)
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


def _identify_recurring_themes(comments: list[dict[str, Any]], min_frequency: int = 3) -> list[dict[str, Any]]:
    """Identify recurring themes by descriptive frequency across a batch."""
    phrase_counts: dict[str, dict[str, int]] = {}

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
                }

            phrase_counts[phrase]["total"] += 1
            if sentiment in ("POSITIVE", "NEGATIVE"):
                phrase_counts[phrase][sentiment.lower()] += 1

    recurring = []
    for phrase, counts in phrase_counts.items():
        if counts["total"] >= min_frequency:
            sentiment_score = (counts["positive"] - counts["negative"]) / max(1, counts["total"])
            recurring.append({
                "theme": phrase,
                "frequency": counts["total"],
                "sentimentScore": round(sentiment_score, 2),
                "positivePercentage": round(counts["positive"] / max(1, counts["total"]) * 100, 1),
                "negativePercentage": round(counts["negative"] / max(1, counts["total"]) * 100, 1),
            })

    recurring.sort(key=lambda x: (-x["frequency"], x["theme"]))
    return recurring[:10]


def _identify_emerging_themes(comments: list[dict[str, Any]], min_frequency: int = 3) -> list[dict[str, Any]]:
    """Identify themes whose relative frequency increased between real early and late periods."""
    timestamped: list[tuple[datetime, dict[str, Any]]] = []
    for item in comments:
        dt = _parse_timestamp(item.get("timestamp"))
        if dt is not None:
            timestamped.append((dt, item))

    periods = _split_periods(timestamped)
    if periods is None:
        return []

    early_comments, late_comments = periods
    early_counts: dict[str, int] = {}
    for item in early_comments:
        for phrase_obj in item.get("keyPhrases", []):
            phrase = _phrase_text(phrase_obj)
            if phrase:
                early_counts[phrase] = early_counts.get(phrase, 0) + 1

    late_counts: dict[str, dict[str, int]] = {}
    for item in late_comments:
        sentiment = item.get("sentiment", "UNKNOWN")
        for phrase_obj in item.get("keyPhrases", []):
            phrase = _phrase_text(phrase_obj)
            if not phrase:
                continue
            if phrase not in late_counts:
                late_counts[phrase] = {"total": 0, "positive": 0, "negative": 0}
            late_counts[phrase]["total"] += 1
            if sentiment in ("POSITIVE", "NEGATIVE"):
                late_counts[phrase][sentiment.lower()] += 1

    emerging = []
    for phrase, counts in late_counts.items():
        early_freq = early_counts.get(phrase, 0)
        late_freq = counts["total"]
        if late_freq < min_frequency:
            continue

        early_rate = early_freq / len(early_comments)
        late_rate = late_freq / len(late_comments)
        if late_rate <= early_rate:
            continue

        sentiment_score = (counts["positive"] - counts["negative"]) / max(1, late_freq)
        emerging.append({
            "theme": phrase,
            "frequency": early_freq + late_freq,
            "earlyFrequency": early_freq,
            "lateFrequency": late_freq,
            "sentimentScore": round(sentiment_score, 2),
            "positivePercentage": round(counts["positive"] / max(1, late_freq) * 100, 1),
            "negativePercentage": round(counts["negative"] / max(1, late_freq) * 100, 1),
        })

    emerging.sort(key=lambda x: (-x["lateFrequency"], -x["frequency"], x["theme"]))
    return emerging[:10]


def _detect_shifting_perception(comments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect topics whose perception is changing across real time periods."""
    phrase_sentiments: dict[str, list[tuple[datetime, str]]] = {}

    for item in comments:
        dt = _parse_timestamp(item.get("timestamp"))
        if dt is None:
            continue

        key_phrases = item.get("keyPhrases", [])
        sentiment = item.get("sentiment", "UNKNOWN")

        for phrase_obj in key_phrases:
            phrase = _phrase_text(phrase_obj)
            if not phrase:
                continue

            if phrase not in phrase_sentiments:
                phrase_sentiments[phrase] = []

            phrase_sentiments[phrase].append((dt, sentiment))

    shifting = []
    for phrase, sentiment_list in phrase_sentiments.items():
        if len(sentiment_list) < 3:
            continue

        periods = _split_periods(sentiment_list)
        if periods is None:
            continue

        early, late = periods
        early_pos = sum(1 for s in early if s == "POSITIVE") / len(early)
        late_pos = sum(1 for s in late if s == "POSITIVE") / len(late)

        change = late_pos - early_pos
        if abs(change) > 0.2:  # Significant change
            shifting.append({
                "topic": phrase,
                "earlySentiment": round(early_pos * 100, 1),
                "lateSentiment": round(late_pos * 100, 1),
                "change": round(change * 100, 1),
                "direction": "improving" if change > 0 else "declining",
            })

    shifting.sort(key=lambda x: (-abs(x["change"]), x["topic"]))

    return shifting[:5]


def _generate_trend_recommendations(
    comments: list[dict[str, Any]],
    *,
    sentiment_trends: dict[str, Any] | None = None,
    emerging_themes: list[dict[str, Any]] | None = None,
    shifting_perception: list[dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """Generate recommendations based on trend analysis."""
    recommendations = []

    trends = sentiment_trends if sentiment_trends is not None else _analyze_sentiment_trends(comments)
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

    emerging = (
        emerging_themes
        if emerging_themes is not None
        else _identify_emerging_themes(comments, min_frequency=2)
    )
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

    shifting = (
        shifting_perception
        if shifting_perception is not None
        else _detect_shifting_perception(comments)
    )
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