import re
from typing import List, Dict

Entity = Dict[str, object]

EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?91[\s-]?)?(?:\d[\s-]?){10}(?!\d)"
)

IP_PATTERN = re.compile(
    r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"
)

SSN_PATTERN = re.compile(
    r"\b\d{3}-\d{2}-\d{4}\b"
)

CREDIT_CARD_PATTERN = re.compile(
    r"\b(?:\d{4}[-\s]?){3}\d{4}\b"
)

DATE_PATTERN = re.compile(
    r"\b(?:"
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|"
    r"\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r",?\s+\d{4}"
    r"|"
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2},?\s+\d{4}"
    r")\b",
    re.IGNORECASE
)


def _find_matches(pattern: "re.Pattern", text: str, entity_type: str) -> List[Entity]:
    entities = []

    for match in pattern.finditer(text):
        entities.append({
            "type": entity_type,
            "text": match.group(),
            "start": match.start(),
            "end": match.end()
        })

    return entities


def detect_regex_entities(text: str) -> List[Entity]:
    entities = []

    entities.extend(_find_matches(EMAIL_PATTERN, text, "EMAIL"))
    entities.extend(_find_matches(PHONE_PATTERN, text, "PHONE"))
    entities.extend(_find_matches(IP_PATTERN, text, "IP_ADDRESS"))
    entities.extend(_find_matches(SSN_PATTERN, text, "SSN"))
    entities.extend(_find_matches(CREDIT_CARD_PATTERN, text, "CREDIT_CARD"))
    entities.extend(_find_matches(DATE_PATTERN, text, "DATE"))

    return entities

def detect_ner_entities(text: str, nlp) -> List[Entity]:
    doc = nlp(text)

    entities = []

    for ent in doc.ents:
        if ent.label_ == "PERSON":
            entity_type = "PERSON"

        elif ent.label_ == "ORG":
            entity_type = "ORGANIZATION"

        elif ent.label_ in {"GPE", "LOC", "FAC"}:
            entity_type = "LOCATION"

        else:
            continue

        entities.append({
            "type": entity_type,
            "text": ent.text,
            "start": ent.start_char,
            "end": ent.end_char
        })

    return entities

def remove_overlaps(entities: List[Entity]) -> List[Entity]:
    entities = sorted(
        entities,
        key=lambda x: (
            int(x["start"]),
            -(int(x["end"]) - int(x["start"]))
        )
    )

    result = []
    last_end = -1

    for entity in entities:
        start = int(entity["start"])
        end = int(entity["end"])

        if start >= last_end:
            result.append(entity)
            last_end = end

    return result


def detect_all(text: str, nlp) -> List[Entity]:
    regex_entities = detect_regex_entities(text)
    ner_entities = detect_ner_entities(text, nlp)

    entities = regex_entities + ner_entities

    return remove_overlaps(entities)
