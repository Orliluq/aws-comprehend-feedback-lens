import argparse
import csv
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from metrics import SENTIMENTS, calculate_metrics

DEFAULT_DATASET = Path(__file__).parent / "dataset" / "labeled_comments.csv"
SUPPORTED_LANGUAGES = {"en", "es", "pt"}


def load_dataset(path: Path, language_override: str | None) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as dataset_file:
        reader = csv.DictReader(dataset_file)
        if not reader.fieldnames or not {"text", "expected"}.issubset(
            set(reader.fieldnames)
        ):
            raise ValueError("Dataset must include text and expected columns.")

        rows: list[dict[str, str]] = []
        for line_number, row in enumerate(reader, start=2):
            text = (row.get("text") or "").strip()
            expected = (row.get("expected") or "").strip().upper()
            language = language_override or (row.get("language") or "").strip()
            if not text:
                raise ValueError(f"Dataset row {line_number} has empty text.")
            if expected not in SENTIMENTS:
                raise ValueError(
                    f"Dataset row {line_number} has an invalid expected sentiment."
                )
            if language not in SUPPORTED_LANGUAGES:
                raise ValueError(
                    f"Dataset row {line_number} must specify language en, es or pt."
                )
            rows.append(
                {
                    "text": text,
                    "expected": expected,
                    "language": language,
                }
            )
    if not rows:
        raise ValueError("Dataset contains no labeled examples.")
    return rows


def _read_sagemaker_sentiment(body: bytes) -> str:
    try:
        payload: Any = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("SageMaker endpoint returned invalid JSON.") from error

    if not isinstance(payload, dict) or not isinstance(payload.get("sentiment"), str):
        raise ValueError(
            'SageMaker endpoint response must be JSON like {"sentiment":"POSITIVE"}.'
        )
    sentiment = payload["sentiment"].upper()
    if sentiment not in SENTIMENTS:
        raise ValueError("SageMaker endpoint returned an unsupported sentiment.")
    return sentiment


def evaluate(
    rows: list[dict[str, str]],
    endpoint_name: str,
    region: str | None,
    comprehend_unit_price: float | None,
    sagemaker_hourly_price: float | None,
    sagemaker_billed_hours: float | None,
) -> dict[str, object]:
    comprehend = boto3.client("comprehend", region_name=region)
    runtime = boto3.client("sagemaker-runtime", region_name=region)
    expected: list[str] = []
    comprehend_predictions: list[str] = []
    sagemaker_predictions: list[str] = []
    comprehend_latencies: list[float] = []
    sagemaker_latencies: list[float] = []
    comprehend_units = 0

    for row in rows:
        text = row["text"]
        language = row["language"]
        expected.append(row["expected"])

        started = time.perf_counter()
        response = comprehend.detect_sentiment(Text=text, LanguageCode=language)
        comprehend_latencies.append((time.perf_counter() - started) * 1000)
        comprehend_predictions.append(response["Sentiment"])
        comprehend_units += max(3, math.ceil(len(text) / 100))

        started = time.perf_counter()
        sage_response = runtime.invoke_endpoint(
            EndpointName=endpoint_name,
            ContentType="application/json",
            Body=json.dumps(
                {"text": text, "languageCode": language}, ensure_ascii=False
            ).encode("utf-8"),
        )
        sagemaker_latencies.append((time.perf_counter() - started) * 1000)
        sagemaker_predictions.append(
            _read_sagemaker_sentiment(sage_response["Body"].read())
        )

    comprehend_cost = (
        comprehend_units * comprehend_unit_price
        if comprehend_unit_price is not None
        else None
    )
    sagemaker_cost = (
        sagemaker_hourly_price * sagemaker_billed_hours
        if sagemaker_hourly_price is not None and sagemaker_billed_hours is not None
        else None
    )

    return {
        "sampleCount": len(rows),
        "models": {
            "amazonComprehend": {
                "metrics": calculate_metrics(expected, comprehend_predictions),
                "meanLatencyMs": _mean(comprehend_latencies),
                "estimatedCostUsd": comprehend_cost,
                "estimatedBillingUnits": comprehend_units,
            },
            "sagemaker": {
                "metrics": calculate_metrics(expected, sagemaker_predictions),
                "meanLatencyMs": _mean(sagemaker_latencies),
                "estimatedCostUsd": sagemaker_cost,
            },
        },
    }


def _mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 2)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare Amazon Comprehend sentiment with a SageMaker endpoint."
    )
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--sagemaker-endpoint", required=True)
    parser.add_argument("--language", choices=sorted(SUPPORTED_LANGUAGES))
    parser.add_argument("--region")
    parser.add_argument(
        "--comprehend-usd-per-unit",
        type=float,
        help="Current regional price per 100-character billing unit.",
    )
    parser.add_argument(
        "--sagemaker-usd-per-hour",
        type=float,
        help="Provisioned endpoint hourly rate for the selected instance.",
    )
    parser.add_argument(
        "--sagemaker-billed-hours",
        type=float,
        help="Endpoint hours to include in the estimate; endpoint runtime is billed.",
    )
    args = parser.parse_args()

    if (args.sagemaker_usd_per_hour is None) != (
        args.sagemaker_billed_hours is None
    ):
        parser.error(
            "--sagemaker-usd-per-hour and --sagemaker-billed-hours must be used together."
        )
    if args.comprehend_usd_per_unit is not None and args.comprehend_usd_per_unit < 0:
        parser.error("--comprehend-usd-per-unit cannot be negative.")
    if args.sagemaker_usd_per_hour is not None and (
        args.sagemaker_usd_per_hour < 0 or args.sagemaker_billed_hours < 0
    ):
        parser.error("SageMaker cost and billed hours cannot be negative.")

    try:
        rows = load_dataset(args.dataset, args.language)
        report = evaluate(
            rows,
            args.sagemaker_endpoint,
            args.region,
            args.comprehend_usd_per_unit,
            args.sagemaker_usd_per_hour,
            args.sagemaker_billed_hours,
        )
    except (OSError, ValueError, BotoCoreError, ClientError) as error:
        print(f"Evaluation failed: {error}", file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
