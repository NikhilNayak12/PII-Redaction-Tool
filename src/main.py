# This script opens the source document, redacts any PII it finds,
# and saves both the cleaned document and a CSV log of the matches.

import csv
import sys
from pathlib import Path

import spacy
from docx import Document

sys.path.insert(0, str(Path(__file__).parent))

from detector import detect_all
from replacer import ReplacementEngine

INPUT_FILE = Path("input/Red Herring Prospectus.docx")
OUTPUT_FILE = Path("output/Redacted_Red_Herring_Prospectus.docx")
DETECTIONS_LOG = Path("output/detected_entities.csv")

# The smaller spaCy model is fast enough for this document and still
# catches the name and organization patterns we care about here.
SPACY_MODEL = "en_core_web_sm"


def replace_text(text, detector, replacement_engine, log_rows):

    entities = detector(text)

    if not entities:
        return text

    for entity in entities:
        log_rows.append({
            "type": entity["type"],
            "text": entity["text"]
        })

    # Replace from the end of the text first so the saved offsets stay
    # correct while we splice values into the string.
    for entity in sorted(
        entities,
        key=lambda x: int(x["start"]),
        reverse=True
    ):
        original = str(entity["text"])
        entity_type = str(entity["type"])

        replacement = replacement_engine.get_replacement(
            original,
            entity_type
        )

        start = int(entity["start"])
        end = int(entity["end"])

        text = text[:start] + replacement + text[end:]

    return text


def process_document():

    print(f"Loading spaCy model ({SPACY_MODEL})...")
    nlp = spacy.load(SPACY_MODEL)

    replacement_engine = ReplacementEngine(seed=42)
    log_rows = []

    def detector(text):
        return detect_all(text, nlp)

    print("Opening document...")
    document = Document(INPUT_FILE)

    # Process the normal document paragraphs first.
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            _rewrite_paragraph(paragraph, detector, replacement_engine, log_rows)

    # Then walk the tables too, because PII often appears there as well.
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    if paragraph.text.strip():
                        _rewrite_paragraph(
                            paragraph, detector, replacement_engine, log_rows
                        )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT_FILE)

    _write_log(log_rows)

    print()
    print("Redaction completed.")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Detections log: {DETECTIONS_LOG}")
    print(f"Unique replacements: {len(replacement_engine.mapping)}")
    print(f"Total detections: {len(log_rows)}")


def _rewrite_paragraph(paragraph, detector, replacement_engine, log_rows):
    # We rebuild the paragraph text so detections can cross run
    # boundaries, then put the redacted text back with minimal fuss.
    original_text = paragraph.text
    new_text = replace_text(
        original_text, detector, replacement_engine, log_rows
    )

    if new_text == original_text:
        return []

    if paragraph.runs:
        paragraph.runs[0].text = new_text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.text = new_text


def _write_log(log_rows):
    DETECTIONS_LOG.parent.mkdir(parents=True, exist_ok=True)

    with open(DETECTIONS_LOG, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["type", "text"])
        writer.writeheader()
        writer.writerows(log_rows)


if __name__ == "__main__":
    process_document()
