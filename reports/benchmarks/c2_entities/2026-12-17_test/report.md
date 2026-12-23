<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# c2_entities v1: test run of 2026-12-17

Which entity technique finds people, organisations and places in English Wikipedia sentences most accurately, as the techniques exist today with their default settings?

Data: wikiann_en v1, test split, 2000 items (unit: sentence). Metric: strict_span_f1, in points, with 95% bootstrap intervals (10,000 resamples). Margin ±2.0 points; α = 0.05 after Holm.

| Technique | strict_span_f1 | 95% interval | Precision | Recall | Partial F1 | Failures | s per 1k tokens | Model |
|---|---|---|---|---|---|---|---|---|
| `spacy_ner_extractor` (control) | 36.7 | [34.4, 38.9] | 38.0 | 35.4 | 58.9 | 0 | 0.256 | `spacy/en_core_web_sm@8fb6f81552` |
| `transformer_ner_extractor` | 49.3 | [47.0, 51.5] | 50.1 | 48.4 | 68.8 | 0 | 1.1288 | `dslim/bert-base-NER@d1a3e8f13f` |
| `gliner_entity_extractor` | 56.0 | [53.9, 58.2] | 54.0 | 58.1 | 70.9 | 0 | 2.7663 | `gliner-community/gliner_small-v2.5@f227d3cd63` |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Strict span F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Strict span F1 | vs 1 | vs 2 | vs 3 |
|---:|---|---:|---|---|---|
| 1 | `gliner_entity_extractor` | 56.0 | – | 🟢 +6.7 | 🟢 +19.3 |
| 2 | `transformer_ner_extractor` | 49.3 | 🔴 −6.7 | – | 🟢 +12.6 |
| 3 | `spacy_ner_extractor` | 36.7 | 🔴 −19.3 | 🔴 −12.6 | – |

<details><summary>The tests behind it: 3 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `gliner_entity_extractor` | `transformer_ner_extractor` | 6.7 | [5.4, 8.1] | 0.0003 | 🟢 better |
| `gliner_entity_extractor` | `spacy_ner_extractor` | 19.3 | [17.4, 21.3] | 0.0003 | 🟢 better |
| `transformer_ner_extractor` | `spacy_ner_extractor` | 12.6 | [10.6, 14.6] | 0.0003 | 🟢 better |

</details>

**Decision (best).** gliner_entity_extractor is ahead of every other technique after Holm correction.

Rule: The technique with the highest strict span F1 is named if its paired difference to every other technique is significant after Holm correction. If every technique it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `b7900841a4cf` with uncommitted changes; 72.443 s in all, peak memory 2524.5 MB. `run.json` has the full record.

Limits:

- One dataset and one kind of text, WikiANN's English Wikipedia sentences with three types. The text is the tokens joined by spaces, so punctuation is spaced, unlike ordinary prose.
- WikiANN's labels were derived automatically from Wikipedia links, so some gold spans are wrong or missing; every technique is scored against the same errors.
- Both splits are drawn from WikiANN's train split. This run does not check whether any model saw these sentences in training.
- The detectors' own type names are scored as they are. spaCy's detector reports NORP (nationalities, religious and political groups) as Organization, which WikiANN does not tag; MISC and spaCy's other types are not scored.
- Default settings (confidence 0.5 for BERT and GLiNER); nothing was tuned, so a tuned technique may rank differently.
- One machine and one run. Inference is deterministic, so the only seeds are the split's and the bootstrap's.

<!-- pager -->

---

↑ [🏁 Benchmark runs: c2_entities](../README.md)

<!-- /pager -->
