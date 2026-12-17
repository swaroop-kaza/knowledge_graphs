## Summary

<!-- What changed, why, and what a user now sees. Link the issue when one exists. -->

## Area

- [ ] Structured construction
- [ ] Text construction
- [ ] Evaluation or the publication gate
- [ ] LLM providers or prompts
- [ ] Graph stores and runtime
- [ ] Research catalog or atlas
- [ ] Benchmarks
- [ ] Documentation

## Modelling and evidence impact

<!-- Write "None" only after checking each line. -->

- Ids or deduplication (a changed id needs the evaluation suites updated and resealed):
- Relationships or schema:
- Evidence or provenance:
- Metrics or thresholds:

## Verification

<!-- Tick only what you ran, and paste the result. -->

- [ ] `make quality`
- [ ] `make test`
- [ ] `make test-real` when models, providers, stores or the construction workflow changed
- [ ] `make product-smoke`
- [ ] the affected notebooks executed, when a technique changed
- [ ] the affected reports regenerated, when an evaluator, fixture or generator changed

```text
command:
result:
```

## Documentation

- [ ] The docs and examples match the new behaviour (`make docs-check` passes).
- [ ] No notebook outputs, local paths, secrets, personal data, datasets or model files are committed.

See [docs/testing.md](https://github.com/swaroop-kaza/knowledge_graphs/blob/main/docs/testing.md) and [docs/implementation-pattern.md](https://github.com/swaroop-kaza/knowledge_graphs/blob/main/docs/implementation-pattern.md).
