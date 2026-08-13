Approach: 
Hybrid regex + spaCy NER (en_core_web_sm). 
Regex handles structured PII (emails, phone numbers, SSNs, credit card numbers, IP addresses, dates). 
spaCy NER handles unstructured PII (person names, organizations, locations/addresses). 
Detected spans are replaced with consistent fake values via Faker("en_IN"), so the same real value maps to the same fake value everywhere it appears in the document.

Tradeoffs / false positives & negatives (see evaluation_report.md for full numbers): 
Emails and phone numbers are detected reliably (P≈1.0, R≈0.95) since they have a predictable shape. 
Person/organization names are the weak point (recall ~0.10 in our sample) — en_core_web_sm struggles on dense label-colon-value legal text (e.g. "Contact Person: X Telephone: Y"), sometimes merging a name with adjacent boilerplate or missing names in slash-separated lists. 
Swapping in en_core_web_lg would meaningfully improve this at the cost of slower processing over the 400+ page document. 
All dates are redacted regardless of whether they're a true date of birth or a corporate date (e.g. incorporation date) — a deliberate choice to over-redact rather than risk missing a real DOB, since this document had no way to reliably distinguish the two from local context alone.