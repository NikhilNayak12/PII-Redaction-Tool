# Evaluation Report

**Approach:** Hand-labeling all 5,205 paragraphs of the source document
wasn't feasible in the time available, so a 51-paragraph sample covering
the PII-dense sections (signatory blocks, banker/registrar contact lists,
incorporation history) was labeled by hand into `tests/ground_truth.csv`.
The detector was then run on that same sample, paragraph-by-paragraph
(matching exactly how `src/main.py` processes the real document), and its
output was compared against the hand labels on distinct (type, text)
pairs -- since the same PII value (e.g. a banker's email) legitimately
repeats many times, catching it once counts the same as catching it ten
times. Comparing full-document output against a partial ground truth would
have inflated false positives with thousands of correct but un-labeled
detections, so scoring only the labeled sample is the methodologically
fair comparison.

**Metrics:** Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = harmonic
mean, Accuracy = TP/(TP+FP+FN) (a set-overlap accuracy -- there's no
meaningful "true negative" for free-text PII detection).

## Results

```
PII Type       TP   FP   FN   Precision   Recall   F1     Accuracy
DATE            0   10    0        0.00     0.00   0.00     0.00
EMAIL           25    0    1        1.00     0.96   0.98     0.96
LOCATION        3    1    1        0.75     0.75   0.75     0.60
ORGANIZATION    1   15    9        0.06     0.10   0.08     0.04
PERSON          2   11   20        0.15     0.09   0.11     0.06
PHONE          10    7    6        0.59     0.62   0.61     0.43
--------------------------------------------------------------------
OVERALL        41   44   37        0.48     0.53   0.50     0.34
```

**Notes:** EMAIL/PHONE score well because they have a predictable regex
shape. PERSON/ORGANIZATION score poorly because en_core_web_sm struggles
on dense "Contact Person: X Telephone: Y" style legal text -- it merges
names with adjacent boilerplate and misses names in slash-separated lists.
DATE shows 0 precision by design: every date in the sample is a real
calendar date, but none are an actual date of birth (they're corporate
incorporation/resolution dates) -- the tool redacts all dates conservatively
rather than trying to distinguish DOB from corporate date, since
under-redacting a real DOB is a wo rse failure than over-redacting a
non-sensitive date.