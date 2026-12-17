<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: c2_entities v1

**Claim.** gliner_entity_extractor is ahead of every other technique after Holm correction.

**Scope.** wikiann_en v1 test split, 2000 sentences; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `spacy_ner_extractor`: strict_span_f1 36.7 [34.4, 38.9]
- `transformer_ner_extractor`: strict_span_f1 49.3 [47.0, 51.5]
- `gliner_entity_extractor`: strict_span_f1 56.0 [53.9, 58.2]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

**Limits.**

- One dataset and one kind of text, WikiANN's English Wikipedia sentences with three types. The text is the tokens joined by spaces, so punctuation is spaced, unlike ordinary prose.
- WikiANN's labels were derived automatically from Wikipedia links, so some gold spans are wrong or missing; every technique is scored against the same errors.
- Both splits are drawn from WikiANN's train split. This run does not check whether any model saw these sentences in training.
- The detectors' own type names are scored as they are. spaCy's detector reports NORP (nationalities, religious and political groups) as Organization, which WikiANN does not tag; MISC and spaCy's other types are not scored.
- Default settings (confidence 0.5 for BERT and GLiNER); nothing was tuned, so a tuned technique may rank differently.
- One machine and one run. Inference is deterministic, so the only seeds are the split's and the bootstrap's.

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: c2_entities](../README.md)

<!-- /pager -->
