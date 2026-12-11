# Metrics

Generated 2026-12-11 17:57 by `python -m evaluation.metrics`.

## Headline

| Metric | Value |
|---|---|
| Extraction accuracy (table values on the cited PDF page) | 100.0% (501/501) |
| Citation accuracy in answers (value on cited page) | 100.0% of 527 citations |
| Retrieval F1 (product sets, 14 queries, developer-phrased) | 1.0 (P 1.0, R 1.0) |
| Ranking Hit@1 / MRR (7 queries, developer-phrased) | 100.0% / 1.0 |
| Product-name resolution (developer-written variants) | 96.4% of 28 |
| Answered when it should have refused | 0 |
| **Accuracy on unseen wording (first run, held-out v2)** | **75%** |
| Latency p50 / p95 (rule-based router; an LLM step adds seconds) | 0.4 / 0.7 ms |

**How to read this.** Extraction and citation accuracy are checked against the PDFs by an independent reader, so they hold for these 20 datasheets. Retrieval scores use gold sets computed separately with pandas, but the questions were phrased by the developer: they show the data layer returns the right products once a question is understood, not how well new wording is understood. For that, use the first-run held-out score (75%).

## Answer accuracy: first run vs now

| Set | First run (untuned) | Now (seen) |
|---|---|---|
| Question map (73, written by me) | 69/73 | 73/73 |
| Held-out v1 (30, independent agent) | 28/30 by behaviour (24/30 strict) | 30/30 |
| Held-out v2 (40, independent agent) | 30/40 | 37/40 |
| Business map (31 Director/business questions, written by me) | 31/31 | 31/31 |
| Held-out Director (40, independent agent) | 26/40 | 40/40 |
| Rephrasing (60 = 10 questions x 6 wordings, independent agent) | 41/60 (strict), 2/10 consistent | 60/60 |

Only first runs estimate new wording. 'Now' is after fixes made with those questions in view.

## Retrieval: product sets

| Question | Gold | Returned | P | R | F1 |
|---|---|---|---|---|---|
| Which boxes work at -20 °C? | 5 | 5 | 1.0 | 1.0 | 1.0 |
| Which boxes are fanless? | 3 | 3 | 1.0 | 1.0 | 1.0 |
| Which boxes have 5G? | 3 | 3 | 1.0 | 1.0 | 1.0 |
| Give me a box with at least 4 cameras | 3 | 3 | 1.0 | 1.0 | 1.0 |
| Give me a box with at least 4 cameras that is still active | 2 | 2 | 1.0 | 1.0 | 1.0 |
| Which box can run off a 48V battery? | 1 | 1 | 1.0 | 1.0 | 1.0 |
| need din rail mounting and 24V DC in | 2 | 2 | 1.0 | 1.0 | 1.0 |
| Which modules run under 15 W? | 3 | 3 | 1.0 | 1.0 | 1.0 |
| Which modules have more than 100 TOPS? | 5 | 5 | 1.0 | 1.0 | 1.0 |
| Which boxes are railway certified? | 1 | 1 | 1.0 | 1.0 | 1.0 |
| Which box takes GMSL cameras? | 1 | 1 | 1.0 | 1.0 | 1.0 |
| Which boxes have CAN bus? | 5 | 5 | 1.0 | 1.0 | 1.0 |
| I need a fanless box that runs at -20 °C, has 5G, takes at least 2 cameras and runs on 24 V. | 2 | 2 | 1.0 | 1.0 | 1.0 |
| Which boxes need 4 PoE cameras? | 1 | 1 | 1.0 | 1.0 | 1.0 |

## Retrieval: rankings

| Question | Correct top | Rank |
|---|---|---|
| which one is the lightest box? | Aetina AIB-MN33-S1 | 1 |
| which box has the most cameras? | Vecow EAC-2100 | 1 |
| what is the fastest module? | NVIDIA Jetson AGX Thor T5000 | 1 |
| which module has the most memory? | NVIDIA IGX T5000, NVIDIA Jetson AGX Thor T5000 | 1 |
| which box has the coldest temperature rating? | AI Blox Blox - MX1010-1, Aetina AIB-MN33-S1, Neousys NRU-120S | 1 |
| Which module has the best AI performance per watt? | NVIDIA Jetson T4000 | 1 |
| rank the agx orin modules by TOPS | NVIDIA Jetson AGX Orin 64GB | 1 |

## Product-name resolution misses

- 'orin nano super devkit': expected NVIDIA Jetson Orin Nano Super Developer Kit, got clarify

## Behaviour

```
{
  "questions": 282,
  "refusal_recall_pct": 100.0,
  "refusal_precision_pct": 100.0,
  "answered_when_should_refuse": 0,
  "clarification_requests": 8,
  "clarify_correct_pct": 100.0,
  "status_mix": {
    "answered": 181,
    "partial": 60,
    "not_in_data": 30,
    "clarify": 8,
    "out_of_scope": 3
  },
  "should_refuse_but_did_not": []
}
```

## Pipeline

```
{
  "pdfs": 20,
  "products": 20,
  "columns": 98,
  "spec_rows_extracted": 466,
  "values_with_page": 603,
  "run_seconds": 0.58,
  "extraction_check": {
    "checked": 501,
    "match": 501,
    "mismatch": 0,
    "accuracy_pct": 100.0,
    "method": "every table value's words found on the cited page by pdftotext"
  },
  "field_fill_rate_pct": 31.0,
  "value_sources": {
    "title/other": 42,
    "derived": 77,
    "table": 501,
    "description": 43
  },
  "data_quality": {
    "warning": 10,
    "info": 42
  },
  "least_filled_columns": {
    "drive_bays_2_5in": 1,
    "application_domains": 1,
    "ecc_memory": 1,
    "lifecycle_until_year": 1,
    "part_number": 1,
    "price_usd": 1,
    "gmsl_camera_inputs": 1,
    "pin_compatible_with": 1
  }
}
```

## Grounding failures

None.
