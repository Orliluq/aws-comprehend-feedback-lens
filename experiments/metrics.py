from collections.abc import Sequence

SENTIMENTS = ("POSITIVE", "NEGATIVE", "NEUTRAL", "MIXED")


def calculate_metrics(
    expected: Sequence[str], predicted: Sequence[str]
) -> dict[str, object]:
    if len(expected) != len(predicted):
        raise ValueError("Expected labels and predictions must have equal lengths.")
    if not expected:
        raise ValueError("At least one labeled example is required.")

    confusion = {label: {item: 0 for item in SENTIMENTS} for label in SENTIMENTS}
    for truth, guess in zip(expected, predicted, strict=True):
        truth_label = truth.upper()
        guess_label = guess.upper()
        if truth_label not in SENTIMENTS or guess_label not in SENTIMENTS:
            raise ValueError("Labels must be POSITIVE, NEGATIVE, NEUTRAL or MIXED.")
        confusion[truth_label][guess_label] += 1

    per_class: dict[str, dict[str, float]] = {}
    for label in SENTIMENTS:
        true_positive = confusion[label][label]
        false_positive = sum(
            confusion[other][label] for other in SENTIMENTS if other != label
        )
        false_negative = sum(
            confusion[label][other] for other in SENTIMENTS if other != label
        )
        precision = _ratio(true_positive, true_positive + false_positive)
        recall = _ratio(true_positive, true_positive + false_negative)
        f1 = _ratio(2 * precision * recall, precision + recall)
        per_class[label] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

    return {
        "accuracy": sum(confusion[label][label] for label in SENTIMENTS)
        / len(expected),
        "precisionMacro": sum(item["precision"] for item in per_class.values())
        / len(SENTIMENTS),
        "recallMacro": sum(item["recall"] for item in per_class.values())
        / len(SENTIMENTS),
        "f1Macro": sum(item["f1"] for item in per_class.values())
        / len(SENTIMENTS),
        "perClass": per_class,
        "confusionMatrix": confusion,
    }


def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0
