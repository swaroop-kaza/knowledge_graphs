<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](../docs/README.md)**

<!-- /nav -->

# 📓 Notebooks

Thirteen notebooks, one per area. Together they run every registered technique on real models and data; `make notebook-check` fails when a technique is not used in any of them, and when a notebook is saved with outputs. Each technique is listed once, under the first notebook that runs it.

[Project overview](../README.md) · [Getting started](../docs/getting-started.md) · [Testing](../docs/testing.md#-running-the-notebooks)

| Notebook | Needs | Techniques it runs |
|---|---|---|
| [01 Data loading and profiling](01_data_loading_and_profiling.ipynb) | nothing | loaders for CSV, JSON, XML, Excel, SQL databases, PDF, Markdown, plain text, email, chat transcripts, API responses and reports; `construction_benchmark_loader` |
| [02 Structured schema mapping and RDF](02_structured_schema_mapping_rdf.ipynb) | nothing | `semantic_column_profiler`, `direct_table_mapper`, `semantic_table_mapper`, `structured_ontology_proposal`, `rdfs_schema_projection`, `skos_vocabulary_projection`, `schema_proposal_workflow`, `property_graph_builder`, `rdf_graph_builder`, `evidence_graph_builder`, `rdf_exporter`, `shacl_validator`, `schema_registry_validator`, `evidence_required_validator` |
| [03 JSONPath, XML and semi-structured mapping](03_jsonpath_xml_semistructured_mapping.ipynb) | nothing | `jsonpath_mapper`, `dotted_path_json_mapper` |
| [04 Text extraction](04_text_extraction_gliner_ollama_labels.ipynb) | Ollama, Hugging Face cache | `regex_entity_extractor`, `gazetteer_entity_extractor`, `spacy_ner_extractor`, `transformer_ner_extractor`, `gliner_entity_extractor`, `llm_label_proposal`, `llm_graph_extractor` |
| [05 Evaluation, resolution and production hardening](05_evaluation_resolution_production_hardening.ipynb) | Ollama, Hugging Face cache | `exact_key_entity_resolver`, `normalized_string_resolver`, `alias_table_resolver`, `rapidfuzz_resolver`, `probabilistic_resolver`, `knowledge_graph_quality_evaluator`, `construction_metrics_evaluator`, `intended_use_metrics_evaluator`, `schema_quality_evaluator`, `claim_evaluation_suite`, `ranking_metrics`, `confidence_threshold_validator`, `pii_redaction_policy`, `incremental_sync_policy`, `human_review_queue` |
| [06 Graph ML](06_graph_ml_capabilities.ipynb) | nothing | `pagerank_enricher`, `connected_components_enricher`, `graph_analytics_enricher`, `node_embedding_enricher`, `link_prediction_enricher` |
| [07 Standards mapping and virtual KGs](07_standards_mapping_and_virtual_kg.ipynb) | nothing | `r2rml_mapper`, `rml_mapper`, `csvw_mapper`, `jsonld_mapper`, `obda_virtual_graph_mapper`, `ontology_aligner` |
| [08 Relation extraction and entity linking](08_relation_extraction_and_entity_linking.ipynb) | Ollama, Hugging Face cache, internet (Wikidata, DBpedia, OpenRefine) | `evidence_first_unstructured_pipeline`, `dependency_pattern_relation_extractor`, `openie_relation_extractor`, `rebel_relation_extractor`, `gliner_relex_claim_extractor`, `gliner_llm_relation_typing_extractor`, `wikidata_linker`, `wikidata_slice`, `dbpedia_linker`, `openrefine_reconciler`, `embedding_resolver`, `cross_encoder_resolver` |
| [09 Enterprise events and observability](09_enterprise_events_and_observability.ipynb) | nothing | loaders for logs, event payloads, HTML, web pages, JSON-LD and scientific papers; `log_event_mapper`, `event_graph_mapper`, `html_metadata_mapper` |
| [10 Graph store ingestion and exports](10_graph_store_ingestion_and_exports.ipynb) | Neo4j, Hugging Face cache | `neo4j_ingestion_adapter`, `ladybug_ingestion_adapter`, `neo4j_exporter`, `ladybug_exporter`, `networkx_exporter`, `neo4j_vector_store_adapter`, `rdflib_sparql_engine`, `neo4j_cypher_engine`, `ladybug_cypher_engine` |
| [11 Graph machine learning](11_graph_machine_learning.ipynb) | nothing | `transe_embedder`, `node2vec_embedder`, `graphsage_link_predictor`, `community_detection_enricher` |
| [12 Graph retrieval and question answering](12_graph_retrieval_and_question_answering.ipynb) | Ollama, Hugging Face cache | `sentence_chunker`, `passage_retriever`, `hybrid_retriever`, `neighbourhood_retriever`, `pagerank_retriever`, `community_retriever`, `text_to_query_answerer`, `retrieval_answerer` |
| [13 Governed answers, agents and memory](13_governed_answers_agents_and_memory.ipynb) | Ollama, Hugging Face cache | `business_semantic_layer`, `semantic_layer_answerer`, `policy_guard`, `role_graph_view`, `dcat_catalogue`, `fact_lookup_verifier`, `grounded_text_verifier`, `bitemporal_fact_store`, `graph_toolbox`, `graph_mcp_server`, `temporal_agent_memory` |

`rebel_relation_extractor` in notebook 08 needs `Babelscape/rebel-large` in the Hugging Face cache (`hf download Babelscape/rebel-large --exclude pytorch_model.bin`, about 1.6 GB); without it the cell prints that command instead of a result. Its offline linking needs the Wikidata copy that [`fetch_wikidata_slice.py`](../scripts/fetch_wikidata_slice.py) makes, and prints that command when it is missing. Notebook 10's RDF import uses the n10s plugin that `compose.yaml` installs, and says how to fix it when the plugin is missing.

To see the full map, technique by technique:

```bash
python scripts/check_notebook_coverage.py --report
```

<!-- pager -->

---

← [🧾 Examples](../examples/README.md) · ↑ [📖 Guide](../docs/README.md) · [🌐 External Data Workspace](../data/external/README.md) →

<!-- /pager -->
