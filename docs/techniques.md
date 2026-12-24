<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · **[🧩 Concepts & techniques](../catalog/generated/landscape.md)** · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · [📖 Guide](README.md)

<!-- /nav -->

# 🛠️ Techniques: what is implemented

Every technique the library implements, by the layers and capabilities of the taxonomy. `make docs` generates this page from the registry ([`scripts/build_docs.py`](../scripts/build_docs.py)), and the atlas shows the same page, so do not edit it by hand. A capability's name (the heading rows) opens its folder; in the atlas it opens the capability's page, with the research behind it. [glossary.md](glossary.md) has the words and [implementation-pattern.md](implementation-pattern.md) the rules.

In total: **116 implementations** in **32 of 52 capabilities**, covering **68 of the 196 techniques** in [`catalog/taxonomy.yaml`](../catalog/taxonomy.yaml). *Kind* says how a technique works, *Reads* is the input it accepts, *Needs* the models or services it loads (`hf:` is a model in the Hugging Face cache) and *Measured in* the latest test run of each benchmark it took part in. [progress.md](progress.md) adds these up.

## 📐 Model & represent

| Implementation | Technique | Kind | Reads | Needs | Measured in |
|---|---|---|---|---|---|
| **[Graph data models](../src/knowledge_graphs/capabilities/graph_data_model/)** | | | | | |
| [`property_graph_builder`](../src/knowledge_graphs/capabilities/graph_data_model/property_graph.py) | Labelled property graph | deterministic | any | nothing | not yet |
| [`rdf_graph_builder`](../src/knowledge_graphs/capabilities/graph_data_model/rdf_graph.py) | RDF triples & quads | ontology | any | nothing | not yet |
| **[Ontologies & schemas](../src/knowledge_graphs/capabilities/ontology_schema/)** | | | | | |
| [`structured_ontology_proposal`](../src/knowledge_graphs/capabilities/ontology_schema/structured_ontology.py) | OWL ontologies | deterministic | csv, sql, excel | nothing | not yet |
| [`rdfs_schema_projection`](../src/knowledge_graphs/capabilities/ontology_schema/rdfs.py) | RDFS schemas | deterministic | any | nothing | not yet |
| [`skos_vocabulary_projection`](../src/knowledge_graphs/capabilities/ontology_schema/skos.py) | SKOS vocabularies & taxonomies | deterministic | any | nothing | not yet |

## 🏗️ Construct

| Implementation | Technique | Kind | Reads | Needs | Measured in |
|---|---|---|---|---|---|
| **[End-to-end construction pipelines](../src/knowledge_graphs/capabilities/construction_pipeline/)** | | | | | |
| [`evidence_first_unstructured_pipeline`](../src/knowledge_graphs/capabilities/construction_pipeline/unstructured_pipeline.py) | Pipeline orchestration | hybrid | text | nothing | not yet |
| **[Structured & semi-structured mapping](../src/knowledge_graphs/capabilities/structured_mapping/)** | | | | | |
| [`csvw_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/standards.py) | Tabular data to graph (CSVW) | ontology | csv | nothing | [c1_records](../reports/benchmarks/c1_records/2026-12-23_test_2/report.md) |
| [`direct_table_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/direct_table_mapper.py) | W3C direct mapping of relational data | deterministic | csv, sql, excel, xml | nothing | [c1_records](../reports/benchmarks/c1_records/2026-12-23_test_2/report.md) |
| [`dotted_path_json_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | deterministic | json, api_response | nothing | [c1_records](../reports/benchmarks/c1_records/2026-12-23_test_2/report.md) |
| [`event_graph_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | deterministic | event_payload, logs | nothing | not yet |
| [`html_metadata_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | rules | html, webpage | nothing | not yet |
| [`jsonld_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/jsonld_mapper.py) | JSON / XML path mapping | ontology | jsonld | nothing | not yet |
| [`jsonpath_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | deterministic | json, api_response | nothing | [c1_records](../reports/benchmarks/c1_records/2026-12-23_test_2/report.md) |
| [`log_event_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | rules | logs | nothing | [c1_records](../reports/benchmarks/c1_records/2026-12-23_test_2/report.md) |
| [`r2rml_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/standards.py) | R2RML / RML declarative mappings | ontology | sql | nothing | not yet |
| [`rml_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/standards.py) | R2RML / RML declarative mappings | ontology | csv, json, xml | nothing | [c1_records](../reports/benchmarks/c1_records/2026-12-23_test_2/report.md) |
| [`semantic_column_profiler`](../src/knowledge_graphs/capabilities/structured_mapping/semantic_profiler.py) | Semantic table interpretation (column typing, cell linking) | deterministic | csv, sql, excel | nothing | not yet |
| [`semantic_table_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/source_catalog.py) | Semantic table interpretation (column typing, cell linking) | deterministic | csv, sql, excel | nothing | [c1_records](../reports/benchmarks/c1_records/2026-12-23_test_2/report.md) |
| **[Virtual knowledge graphs (OBDA)](../src/knowledge_graphs/capabilities/virtual_kg/)** | | | | | |
| [`obda_virtual_graph_mapper`](../src/knowledge_graphs/capabilities/virtual_kg/obda.py) | OBDA query rewriting | ontology | sql | nothing | not yet |
| **[Entity extraction & typing](../src/knowledge_graphs/capabilities/entity_extraction/)** | | | | | |
| [`spacy_ner_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/mentions.py) | Sequence-labelling NER (CRF / BERT) | nlp | text | `spacy:en_core_web_sm` | [c2_entities](../reports/benchmarks/c2_entities/2026-12-17_test/report.md) |
| [`transformer_ner_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/mentions.py) | Sequence-labelling NER (CRF / BERT) | ml | text | `hf:dslim/bert-base-NER` | [c2_entities](../reports/benchmarks/c2_entities/2026-12-17_test/report.md) |
| [`gazetteer_entity_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/gazetteer.py) | Rule, pattern and gazetteer extraction | rules | text | nothing | not yet |
| [`regex_entity_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/regex.py) | Rule, pattern and gazetteer extraction | rules | text | nothing | not yet |
| [`gliner_entity_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/gliner.py) | Zero-shot / open-label NER (GLiNER) | ml | text | `hf:gliner-community/gliner_small-v2.5` | [c2_entities](../reports/benchmarks/c2_entities/2026-12-17_test/report.md) |
| **[Relation & triple extraction](../src/knowledge_graphs/capabilities/relation_extraction/)** | | | | | |
| [`gliner_relation_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/model_relations.py) | Joint entity–relation (triple) extraction | ml | text | `hf:knowledgator/gliner-relex-large-v1.0` | not yet |
| [`gliner_relex_claim_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/model_relations.py) | Joint entity–relation (triple) extraction | ml | text | `hf:knowledgator/gliner-relex-large-v1.0` | not yet |
| [`openie_relation_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/relations.py) | Open information extraction | nlp | text | nothing | not yet |
| [`dependency_pattern_relation_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/relations.py) | Pattern-based relation extraction (lexico-syntactic, dependency paths) | rules | text | nothing | not yet |
| [`rebel_relation_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/relations.py) | Generative seq2seq extraction (REBEL-style) | ml | text | `hf:Babelscape/rebel-large` | not yet |
| [`gliner_llm_relation_typing_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/relations.py) | Zero-shot and LLM relation classification | hybrid | text | `hf:gliner-community/gliner_small-v2.5`, `llm` | not yet |
| **[LLM-based KG construction](../src/knowledge_graphs/capabilities/llm_kg_construction/)** | | | | | |
| [`llm_graph_extractor`](../src/knowledge_graphs/capabilities/llm_kg_construction/graph_extraction.py) | Schema/ontology-guided LLM extraction | llm | text | `llm` | not yet |
| **[Ontology learning & LLM-assisted ontology engineering](../src/knowledge_graphs/capabilities/ontology_learning/)** | | | | | |
| [`llm_label_proposal`](../src/knowledge_graphs/capabilities/ontology_learning/label_proposal.py) | LLM-assisted ontology engineering | llm | text | `llm` | not yet |
| [`schema_proposal_workflow`](../src/knowledge_graphs/capabilities/ontology_learning/schema_proposal.py) | Ontology population | deterministic | csv, sql, excel | nothing | not yet |
| **[Document & multimodal ingestion](../src/knowledge_graphs/capabilities/document_ingestion/)** | | | | | |
| [`sentence_chunker`](../src/knowledge_graphs/capabilities/document_ingestion/chunking.py) | Chunking & segmentation | rules | text | nothing | not yet |
| [`pdf_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | PDF & layout-aware parsing | rules | pdf | nothing | not yet |
| [`report_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | PDF & layout-aware parsing | rules | report | nothing | not yet |
| [`scientific_paper_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | PDF & layout-aware parsing | rules | scientific_paper | nothing | not yet |
| [`api_response_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | api_response | nothing | not yet |
| [`chat_transcript_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | chat_transcript | nothing | not yet |
| [`csv_loader`](../src/knowledge_graphs/capabilities/document_ingestion/csv_loader.py) | Source connectors (files, databases, APIs, messages) | deterministic | csv | nothing | not yet |
| [`email_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | email | nothing | not yet |
| [`event_payload_loader`](../src/knowledge_graphs/capabilities/document_ingestion/payload_loaders.py) | Source connectors (files, databases, APIs, messages) | deterministic | event_payload | nothing | not yet |
| [`excel_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | excel | nothing | not yet |
| [`html_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | html | nothing | not yet |
| [`json_loader`](../src/knowledge_graphs/capabilities/document_ingestion/json_loader.py) | Source connectors (files, databases, APIs, messages) | deterministic | json | nothing | not yet |
| [`jsonld_loader`](../src/knowledge_graphs/capabilities/document_ingestion/payload_loaders.py) | Source connectors (files, databases, APIs, messages) | ontology | jsonld | nothing | not yet |
| [`log_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | logs | nothing | not yet |
| [`markdown_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | markdown | nothing | not yet |
| [`sql_database_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | sql, relational_table | nothing | not yet |
| [`text_loader`](../src/knowledge_graphs/capabilities/document_ingestion/text_loader.py) | Source connectors (files, databases, APIs, messages) | deterministic | text, long_form_document | nothing | not yet |
| [`webpage_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | webpage | `network` | not yet |
| [`xml_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | xml | nothing | not yet |
| **[Incremental & streaming construction](../src/knowledge_graphs/capabilities/incremental_construction/)** | | | | | |
| [`incremental_sync_policy`](../src/knowledge_graphs/capabilities/incremental_construction/watermarks.py) | Change detection & upserts | deterministic | any | nothing | not yet |

Not implemented yet in this layer: Events, causality & temporal facts from text, Code knowledge graphs.

## 🔗 Integrate & curate

| Implementation | Technique | Kind | Reads | Needs | Measured in |
|---|---|---|---|---|---|
| **[Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/)** | | | | | |
| [`cross_encoder_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/neural_matching.py) | ML / LLM entity matching | ml | any | `hf:cross-encoder/stsb-roberta-base` | [e1_matching](../reports/benchmarks/e1_matching/2026-12-23_test_4/report.md) |
| [`embedding_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/neural_matching.py) | ML / LLM entity matching | embedding | any | `hf:sentence-transformers/all-MiniLM-L6-v2` | [e1_matching](../reports/benchmarks/e1_matching/2026-12-23_test_4/report.md) |
| [`probabilistic_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/probabilistic.py) | Probabilistic record linkage (Fellegi–Sunter, Splink) | ml | any | nothing | [e1_matching](../reports/benchmarks/e1_matching/2026-12-23_test_4/report.md) |
| [`alias_table_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/matchers.py) | Deterministic and string-similarity matching | rules | any | nothing | not yet |
| [`exact_key_entity_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/exact.py) | Deterministic and string-similarity matching | deterministic | any | nothing | [e1_matching](../reports/benchmarks/e1_matching/2026-12-23_test_4/report.md) |
| [`normalized_string_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/matchers.py) | Deterministic and string-similarity matching | rules | any | nothing | [e1_matching](../reports/benchmarks/e1_matching/2026-12-23_test_4/report.md) |
| [`rapidfuzz_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/matchers.py) | Deterministic and string-similarity matching | rules | any | nothing | [e1_matching](../reports/benchmarks/e1_matching/2026-12-23_test_4/report.md) |
| **[Entity linking](../src/knowledge_graphs/capabilities/entity_linking/)** | | | | | |
| [`dbpedia_linker`](../src/knowledge_graphs/capabilities/entity_linking/linking.py) | Candidate generation (alias / dense retrieval) | rules | any | `network` | not yet |
| [`openrefine_reconciler`](../src/knowledge_graphs/capabilities/entity_linking/linking.py) | Candidate generation (alias / dense retrieval) | human | any | `network` | not yet |
| [`wikidata_linker`](../src/knowledge_graphs/capabilities/entity_linking/linking.py) | Candidate generation (alias / dense retrieval) | rules | any | `network` | not yet |
| **[Ontology & schema matching](../src/knowledge_graphs/capabilities/ontology_matching/)** | | | | | |
| [`ontology_aligner`](../src/knowledge_graphs/capabilities/ontology_matching/alignment.py) | Lexical & structural matching | rules | any | nothing | not yet |
| **[Validation & constraints](../src/knowledge_graphs/capabilities/validation_constraints/)** | | | | | |
| [`confidence_threshold_validator`](../src/knowledge_graphs/capabilities/validation_constraints/validation.py) | Rule-based fact and graph validation | deterministic | any | nothing | not yet |
| [`evidence_required_validator`](../src/knowledge_graphs/capabilities/validation_constraints/validation.py) | Rule-based fact and graph validation | deterministic | any | nothing | not yet |
| [`schema_registry_validator`](../src/knowledge_graphs/capabilities/validation_constraints/validation.py) | Rule-based fact and graph validation | ontology | any | nothing | not yet |
| [`shacl_validator`](../src/knowledge_graphs/capabilities/validation_constraints/shacl.py) | SHACL shapes | ontology | any | nothing | not yet |
| **[Provenance, evidence & versioning](../src/knowledge_graphs/capabilities/provenance_versioning/)** | | | | | |
| [`bitemporal_fact_store`](../src/knowledge_graphs/capabilities/provenance_versioning/bitemporal.py) | Bitemporal validity | deterministic | any | nothing | not yet |
| [`evidence_graph_builder`](../src/knowledge_graphs/capabilities/provenance_versioning/evidence_graph.py) | PROV-O provenance | deterministic | any | nothing | not yet |

Not implemented yet in this layer: Entity alignment across KGs, Quality assessment & refinement.

## 🗄️ Store & query

| Implementation | Technique | Kind | Reads | Needs | Measured in |
|---|---|---|---|---|---|
| **[Graph databases & triple stores](../src/knowledge_graphs/capabilities/graph_storage/)** | | | | | |
| [`networkx_exporter`](../src/knowledge_graphs/capabilities/graph_storage/exporters.py) | In-memory graph libraries (NetworkX, igraph) | deterministic | any | nothing | [s1_stores](../reports/benchmarks/s1_stores/2026-12-23_test_2/report.md) |
| [`ladybug_exporter`](../src/knowledge_graphs/capabilities/graph_storage/exporters.py) | Property-graph databases (Neo4j, Memgraph, Kuzu, FalkorDB…) | deterministic | any | nothing | not yet |
| [`ladybug_ingestion_adapter`](../src/knowledge_graphs/capabilities/graph_storage/ingestion.py) | Property-graph databases (Neo4j, Memgraph, Kuzu, FalkorDB…) | deterministic | any | `ladybug` | [s1_stores](../reports/benchmarks/s1_stores/2026-12-23_test_2/report.md) |
| [`neo4j_exporter`](../src/knowledge_graphs/capabilities/graph_storage/exporters.py) | Property-graph databases (Neo4j, Memgraph, Kuzu, FalkorDB…) | deterministic | any | nothing | not yet |
| [`neo4j_ingestion_adapter`](../src/knowledge_graphs/capabilities/graph_storage/ingestion.py) | Property-graph databases (Neo4j, Memgraph, Kuzu, FalkorDB…) | deterministic | any | `neo4j` | [s1_stores](../reports/benchmarks/s1_stores/2026-12-23_test_2/report.md) |
| [`rdf_exporter`](../src/knowledge_graphs/capabilities/graph_storage/exporters.py) | RDF triple stores (GraphDB, Stardog, Jena, Virtuoso…) | ontology | any | nothing | not yet |
| **[Graph query languages](../src/knowledge_graphs/capabilities/graph_query/)** | | | | | |
| [`ladybug_cypher_engine`](../src/knowledge_graphs/capabilities/graph_query/cypher.py) | Cypher / openCypher / ISO GQL | deterministic | any | `ladybug` | [s1_stores](../reports/benchmarks/s1_stores/2026-12-23_test_2/report.md) |
| [`neo4j_cypher_engine`](../src/knowledge_graphs/capabilities/graph_query/cypher.py) | Cypher / openCypher / ISO GQL | deterministic | any | `neo4j` | not yet |
| [`rdflib_sparql_engine`](../src/knowledge_graphs/capabilities/graph_query/sparql.py) | SPARQL | deterministic | any | nothing | [s1_stores](../reports/benchmarks/s1_stores/2026-12-23_test_2/report.md) |
| **[Graph algorithms & analytics](../src/knowledge_graphs/capabilities/graph_analytics/)** | | | | | |
| [`pagerank_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Centrality & PageRank | ml | any | nothing | not yet |
| [`community_detection_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Community detection (Leiden/Louvain) | ml | any | nothing | not yet |
| [`connected_components_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Graph features & node embeddings (node2vec) | deterministic | any | nothing | not yet |
| [`graph_analytics_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Graph features & node embeddings (node2vec) | deterministic | any | nothing | not yet |
| [`node2vec_embedder`](../src/knowledge_graphs/capabilities/graph_analytics/node2vec.py) | Graph features & node embeddings (node2vec) | ml | any | `torch` | not yet |
| [`node_embedding_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Graph features & node embeddings (node2vec) | deterministic | any | nothing | not yet |

Not implemented yet in this layer: Visualisation & exploration.

## 🧠 Reason & learn

| Implementation | Technique | Kind | Reads | Needs | Measured in |
|---|---|---|---|---|---|
| **[Knowledge graph embeddings](../src/knowledge_graphs/capabilities/kg_embedding/)** | | | | | |
| [`transe_embedder`](../src/knowledge_graphs/capabilities/kg_embedding/transe.py) | Translational models (TransE family) | ml | any | `pykeen` | not yet |
| **[Link prediction & KG completion](../src/knowledge_graphs/capabilities/link_prediction/)** | | | | | |
| [`graphsage_link_predictor`](../src/knowledge_graphs/capabilities/link_prediction/graphsage.py) | Inductive completion (unseen entities) | ml | any | `torch`, `torch_geometric` | not yet |
| [`link_prediction_enricher`](../src/knowledge_graphs/capabilities/link_prediction/heuristics.py) | Transductive completion | deterministic | any | nothing | not yet |

Not implemented yet in this layer: Symbolic reasoning & rules, Rule mining & learning, Graph neural networks on KGs, Temporal KG reasoning, Multi-hop & complex logical query answering, Neuro-symbolic integration, KG & graph foundation models.

## ✨ Retrieve & generate

| Implementation | Technique | Kind | Reads | Needs | Measured in |
|---|---|---|---|---|---|
| **[GraphRAG](../src/knowledge_graphs/capabilities/graphrag/)** | | | | | |
| [`community_retriever`](../src/knowledge_graphs/capabilities/graphrag/communities.py) | Community-summary GraphRAG (global search) | hybrid | any | nothing | not yet |
| [`hybrid_retriever`](../src/knowledge_graphs/capabilities/graphrag/retrievers.py) | Hybrid vector + graph retrieval | hybrid | any | nothing | [q1_graph_answers](../reports/benchmarks/q1_graph_answers/2026-12-24_test_2/report.md) |
| [`neo4j_vector_store_adapter`](../src/knowledge_graphs/capabilities/graphrag/vector_store.py) | Hybrid vector + graph retrieval | embedding | any | `neo4j`, `hf:sentence-transformers/all-MiniLM-L6-v2` | not yet |
| [`passage_retriever`](../src/knowledge_graphs/capabilities/graphrag/retrievers.py) | Hybrid vector + graph retrieval | embedding | any | nothing | [q1_graph_answers](../reports/benchmarks/q1_graph_answers/2026-12-24_test_2/report.md) |
| [`neighbourhood_retriever`](../src/knowledge_graphs/capabilities/graphrag/retrievers.py) | Local subgraph / neighbourhood retrieval | hybrid | any | nothing | [q1_graph_answers](../reports/benchmarks/q1_graph_answers/2026-12-24_test_2/report.md) |
| [`pagerank_retriever`](../src/knowledge_graphs/capabilities/graphrag/retrievers.py) | Personalised-PageRank retrieval (HippoRAG) | hybrid | any | nothing | [q1_graph_answers](../reports/benchmarks/q1_graph_answers/2026-12-24_test_2/report.md) |
| **[KG question answering & text-to-query](../src/knowledge_graphs/capabilities/kgqa/)** | | | | | |
| [`retrieval_answerer`](../src/knowledge_graphs/capabilities/kgqa/retrieval.py) | Retrieval-based KGQA | llm | any | `ollama` | not yet |
| [`text_to_query_answerer`](../src/knowledge_graphs/capabilities/kgqa/text_to_query.py) | Text-to-SPARQL / text-to-Cypher | llm | any | `ollama` | not yet |
| **[Hallucination detection & fact verification](../src/knowledge_graphs/capabilities/fact_verification/)** | | | | | |
| [`fact_lookup_verifier`](../src/knowledge_graphs/capabilities/fact_verification/lookup.py) | Claim verification against KG | deterministic | any | nothing | not yet |
| [`grounded_text_verifier`](../src/knowledge_graphs/capabilities/fact_verification/grounding.py) | Hallucination detection & mitigation | llm | any | `ollama` | not yet |
| **[Agent memory & context graphs](../src/knowledge_graphs/capabilities/agent_memory/)** | | | | | |
| [`temporal_agent_memory`](../src/knowledge_graphs/capabilities/agent_memory/memory.py) | Temporal memory graphs (Graphiti/Zep) | hybrid | any | `ollama` | not yet |
| **[Graph tools for agents (MCP & frameworks)](../src/knowledge_graphs/capabilities/agent_tool_interface/)** | | | | | |
| [`graph_mcp_server`](../src/knowledge_graphs/capabilities/agent_tool_interface/server.py) | MCP servers for graphs | deterministic | any | nothing | not yet |
| [`graph_toolbox`](../src/knowledge_graphs/capabilities/agent_tool_interface/toolbox.py) | MCP servers for graphs | deterministic | any | nothing | not yet |

Not implemented yet in this layer: LLM reasoning on graphs, Knowledge-enhanced & knowledge-edited LLMs, Graph-to-text generation.

## 📊 Evaluate

| Implementation | Technique | Kind | Reads | Needs | Measured in |
|---|---|---|---|---|---|
| **[Open & reference knowledge graphs](../src/knowledge_graphs/capabilities/open_knowledge_graphs/)** | | | | | |
| [`wikidata_slice`](../src/knowledge_graphs/capabilities/open_knowledge_graphs/wikidata.py) | Wikidata | deterministic | any | nothing | not yet |
| **[Benchmarks & datasets](../src/knowledge_graphs/capabilities/benchmark_datasets/)** | | | | | |
| [`construction_benchmark_loader`](../src/knowledge_graphs/capabilities/benchmark_datasets/construction.py) | Construction / extraction benchmarks | deterministic | any | nothing | not yet |
| **[Evaluation metrics & methodology](../src/knowledge_graphs/capabilities/evaluation_metrics/)** | | | | | |
| [`claim_evaluation_suite`](../src/knowledge_graphs/capabilities/evaluation_metrics/claim_evaluations.py) | Knowledge graph quality and construction metrics | deterministic | any | nothing | not yet |
| [`construction_metrics_evaluator`](../src/knowledge_graphs/capabilities/evaluation_metrics/construction_metrics.py) | Knowledge graph quality and construction metrics | deterministic | any | nothing | not yet |
| [`knowledge_graph_quality_evaluator`](../src/knowledge_graphs/capabilities/evaluation_metrics/quality_gates.py) | Knowledge graph quality and construction metrics | deterministic | any | nothing | not yet |
| [`schema_quality_evaluator`](../src/knowledge_graphs/capabilities/evaluation_metrics/schema_quality.py) | Knowledge graph quality and construction metrics | deterministic | any | nothing | not yet |
| [`intended_use_metrics_evaluator`](../src/knowledge_graphs/capabilities/evaluation_metrics/intended_use_metrics.py) | RAG / LLM-as-judge evaluation | deterministic | any | nothing | not yet |
| [`ranking_metrics`](../src/knowledge_graphs/capabilities/evaluation_metrics/ranking.py) | Ranking metrics (MRR, Hits@k) | deterministic | any | nothing | not yet |

## 🏛️ Operate & govern

| Implementation | Technique | Kind | Reads | Needs | Measured in |
|---|---|---|---|---|---|
| **[Semantic layer, enterprise KG & governance](../src/knowledge_graphs/capabilities/semantic_layer_governance/)** | | | | | |
| [`dcat_catalogue`](../src/knowledge_graphs/capabilities/semantic_layer_governance/catalogue.py) | Data catalogues & metadata (DCAT) | deterministic | any | nothing | not yet |
| [`policy_guard`](../src/knowledge_graphs/capabilities/semantic_layer_governance/policies.py) | Data governance & policies | rules | any | nothing | not yet |
| [`business_semantic_layer`](../src/knowledge_graphs/capabilities/semantic_layer_governance/terms.py) | Ontology-backed semantic layer | ontology | any | nothing | not yet |
| [`semantic_layer_answerer`](../src/knowledge_graphs/capabilities/semantic_layer_governance/questions.py) | Ontology-backed semantic layer | llm | any | `ollama` | not yet |
| **[Privacy, security & federated KGs](../src/knowledge_graphs/capabilities/privacy_federation/)** | | | | | |
| [`role_graph_view`](../src/knowledge_graphs/capabilities/privacy_federation/access.py) | Access control & policies | rules | any | nothing | not yet |
| [`pii_redaction_policy`](../src/knowledge_graphs/capabilities/privacy_federation/pii.py) | Privacy preservation & PII | rules | any | nothing | not yet |
| **[Human-in-the-loop curation](../src/knowledge_graphs/capabilities/human_review/)** | | | | | |
| [`human_review_queue`](../src/knowledge_graphs/capabilities/human_review/review_queue.py) | Review queues and adjudication | human | any | nothing | not yet |

<!-- pager -->

---

← [🔤 Glossary](glossary.md) · ↑ [🧩 Concepts & techniques](../catalog/generated/landscape.md)

<!-- /pager -->
