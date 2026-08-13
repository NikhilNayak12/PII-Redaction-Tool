# This file compares detector output against a small hand-labeled sample
# so the scores stay fair and do not get polluted by unlabeled text.

import csv
import sys
from pathlib import Path
from typing import Dict, Set, Tuple

sys.path.insert(0, str(Path(__file__).parent))

import spacy

from detector import detect_all

GROUND_TRUTH_FILE = Path("tests/ground_truth.csv")
SAMPLE_TEXT_FILE = Path("tests/sample_text.txt")
REPORT_FILE = Path("evaluation_report.md")
SPACY_MODEL = "en_core_web_sm"


def _normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


def _load_ground_truth(path: Path) -> Set[Tuple[str, str]]:
    pairs = set()
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            entity_type = row["type"].strip().upper()
            text = _normalize(row["text"])
            if text:
                pairs.add((entity_type, text))
    return pairs


def _detect_on_sample(path: Path, nlp) -> Set[Tuple[str, str]]:
    # The sample file keeps paragraphs separated by blank lines, so we
    # feed them in one by one just like the main redaction flow does.
    raw_paragraphs = path.read_text(encoding="utf-8").split("\n\n")

    pairs = set()
    for paragraph in raw_paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        for e in detect_all(paragraph, nlp):
            pairs.add((str(e["type"]).upper(), _normalize(str(e["text"]))))

    return pairs


def _types(pairs: Set[Tuple[str, str]]) -> Set[str]:
    return {t for t, _ in pairs}


def evaluate(ground_truth: Set[Tuple[str, str]],
             detected: Set[Tuple[str, str]]) -> Dict[str, Dict[str, float]]:

    results = {}
    all_types = sorted(_types(ground_truth) | _types(detected))

    for entity_type in all_types + ["OVERALL"]:
        if entity_type == "OVERALL":
            gt, det = ground_truth, detected
        else:
            gt = {p for p in ground_truth if p[0] == entity_type}
            det = {p for p in detected if p[0] == entity_type}

        tp = len(gt & det)
        fp = len(det - gt)
        fn = len(gt - det)

        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) else 0.0
        )
        accuracy = tp / (tp + fp + fn) if (tp + fp + fn) else 0.0

        results[entity_type] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall,
            "f1": f1, "accuracy": accuracy,
        }

    return results


def format_report(results: Dict[str, Dict[str, float]]) -> str:
    lines = ["# Evaluation Report\n"]
    lines.append(
        "Evaluated by running the detector on `tests/sample_text.txt` "
        "(51 hand-picked paragraphs from the source prospectus) and "
        "comparing distinct `(type, text)` pairs against the human-labeled "
        "`tests/ground_truth.csv`.\n"
    )
    lines.append("| PII Type | TP | FP | FN | Precision | Recall | F1 | Accuracy |")
    lines.append("|---|---|---|---|---|---|---|---|")

    for entity_type in [t for t in results if t != "OVERALL"]:
        r = results[entity_type]
        lines.append(
            f"| {entity_type} | {r['tp']} | {r['fp']} | {r['fn']} | "
            f"{r['precision']:.2f} | {r['recall']:.2f} | {r['f1']:.2f} | "
            f"{r['accuracy']:.2f} |"
        )

    r = results["OVERALL"]
    lines.append(
        f"| **OVERALL** | {r['tp']} | {r['fp']} | {r['fn']} | "
        f"**{r['precision']:.2f}** | **{r['recall']:.2f}** | "
        f"**{r['f1']:.2f}** | **{r['accuracy']:.2f}** |"
    )

    return "\n".join(lines) + "\n"


def main():
    if not GROUND_TRUTH_FILE.exists():
        raise SystemExit(f"Ground truth file not found: {GROUND_TRUTH_FILE}")
    if not SAMPLE_TEXT_FILE.exists():
        raise SystemExit(f"Sample text file not found: {SAMPLE_TEXT_FILE}")

    print(f"Loading spaCy model ({SPACY_MODEL})...")
    nlp = spacy.load(SPACY_MODEL)

    ground_truth = _load_ground_truth(GROUND_TRUTH_FILE)
    detected = _detect_on_sample(SAMPLE_TEXT_FILE, nlp)

    results = evaluate(ground_truth, detected)
    report = format_report(results)

    print(report)

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"Report written to {REPORT_FILE}")


if __name__ == "__main__":
    main()
