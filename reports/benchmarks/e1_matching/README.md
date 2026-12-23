<!-- nav -->

[🏠 Home](../../../README.md) · **[💡 Findings](../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../catalog/generated/landscape.md) · [📚 Sources](../../../catalog/generated/sources.md) · [🗺️ Plan](../../../catalog/generated/plan.md) · [📖 Guide](../../../docs/README.md)

<!-- /nav -->

# 🏁 Benchmark runs: e1_matching

Written by `make bench BENCH=e1_matching`, one row per run, by date. The spec is [benchmarks/e1_matching/spec.yaml](../../../benchmarks/e1_matching/spec.yaml), and [benchmarks.md](../../../docs/benchmarks.md) explains how a run becomes a conclusion.

| Run | Spec | Split | Items | Decision | Files |
|---|---|---|---|---|---|
| 2026-12-22_dev | v1 | dev | 1000 | **abt_buy**: nothing named (none within limit)<br>**amazon_google**: nothing named (none within limit)<br>**dblp_acm**: nothing named (none within limit)<br>**dblp_scholar**: nothing named (none within limit) | [report](2026-12-22_dev/report.md) |
| 2026-12-23_dev | v2 | dev | 1000 | **abt_buy**: nothing named (none within limit)<br>**amazon_google**: nothing named (none within limit)<br>**dblp_acm**: nothing named (none within limit)<br>**dblp_scholar**: nothing named (none within limit) | [report](2026-12-23_dev/report.md) · [changes](2026-12-23_dev/changes.md) |
| 2026-12-23_dev_2 | v3 | dev | 3250 | **abt_buy**: nothing named (none within limit)<br>**amazon_google**: records_left_alone (only one)<br>**dblp_acm**: probabilistic_resolver (best)<br>**dblp_scholar**: records_left_alone (only one) | [report](2026-12-23_dev_2/report.md) |
| 2026-12-23_dev_3 | v4 | dev | 3250 | **abt_buy**: nothing named (none within limit)<br>**amazon_google**: records_left_alone (only one)<br>**dblp_acm**: probabilistic_resolver (equivalent)<br>**dblp_scholar**: records_left_alone (only one) | [report](2026-12-23_dev_3/report.md) |
| 2026-12-23_test | v1 | test | 3800 | **abt_buy**: cross_encoder_resolver (only one)<br>**amazon_google**: cross_encoder_resolver (only one)<br>**dblp_acm**: cross_encoder_resolver (only one)<br>**dblp_scholar**: cross_encoder_resolver (only one)<br>⚠️ The cross-encoder is named only because it joined almost nothing: it found at most 0.1% of the true pairs, and joining nothing breaks no limit. No resolver was usable with its default settings. In version 2, leaving the records alone is the control, so a resolver has to beat it. | [report](2026-12-23_test/report.md) · [conclusion](2026-12-23_test/conclusion.md) |
| 2026-12-23_test_2 | v2 | test | 3800 | **abt_buy**: records_left_alone (equivalent)<br>**amazon_google**: records_left_alone (only one)<br>**dblp_acm**: probabilistic_resolver (best)<br>**dblp_scholar**: records_left_alone (only one) | [report](2026-12-23_test_2/report.md) · [conclusion](2026-12-23_test_2/conclusion.md) · [changes](2026-12-23_test_2/changes.md) |
| 2026-12-23_test_3 | v3 | test | 3800 | **abt_buy**: records_left_alone (only one)<br>**amazon_google**: records_left_alone (only one)<br>**dblp_acm**: probabilistic_resolver (best)<br>**dblp_scholar**: records_left_alone (only one)<br>⚠️ On three datasets the rule names leaving the records alone. That is about the limit and not about usefulness: every resolver that compares records scores higher there, but none stays surely below 1%. The limit is strict for these labels: on Abt-Buy even exact_key_entity_resolver, which joins only identical names, is at 1.4%. Compared with version 2, all twelve rates of the three similarity resolvers fell, and that of probabilistic_resolver rose on Abt-Buy (0% to 1.1%) and on DBLP-Scholar (1.2% to 2.4%). | [report](2026-12-23_test_3/report.md) · [conclusion](2026-12-23_test_3/conclusion.md) · [changes](2026-12-23_test_3/changes.md) |
| 2026-12-23_test_4 | v4 | test | 3800 | **abt_buy**: records_left_alone (only one)<br>**amazon_google**: records_left_alone (only one)<br>**dblp_acm**: probabilistic_resolver (equivalent)<br>**dblp_scholar**: records_left_alone (only one)<br>⚠️ The seven entries of version 3 scored exactly the same here. The two new ones say what the pairs left open are worth. probabilistic_100_answers got its answers from the labels, so it shows the best that 100 answers can do, and it is no resolver that works by itself. probabilistic_from_half has the highest or second-highest score everywhere, and pays with wrong joins: 110 of 1,000 products on Amazon-Google instead of 18. On three datasets the rule still names leaving the records alone, because nothing else stays surely below the limit of 1%. | [report](2026-12-23_test_4/report.md) · [conclusion](2026-12-23_test_4/conclusion.md) · [changes](2026-12-23_test_4/changes.md) |

<!-- pager -->

---

↑ [🏁 Benchmark runs](../README.md)

<!-- /pager -->
