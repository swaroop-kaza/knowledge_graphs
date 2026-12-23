<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · **[🧩 Concepts & techniques](../catalog/generated/landscape.md)** · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · [📖 Guide](README.md)

<!-- /nav -->

# 🛠️ Techniques: what is implemented

Every technique the library implements, by the layers and capabilities of the taxonomy. `make docs` generates this page from the registry ([`scripts/build_docs.py`](../scripts/build_docs.py)), and the atlas shows the same page, so do not edit it by hand. A capability's name (the heading rows) opens its folder; in the atlas it opens the capability's page, with the research behind it. [glossary.md](glossary.md) has the words and [implementation-pattern.md](implementation-pattern.md) the rules.

In total: **115 implementations** in **32 of 52 capabilities**, covering **68 of the 196 techniques** in [`catalog/taxonomy.yaml`](../catalog/taxonomy.yaml). *Kind* says how a technique works, *Reads* is the input it accepts and *Needs* the models or services it loads (`hf:` is a model in the Hugging Face cache).

## 📐 Model & represent

| Implementation | Technique | Kind | Reads | Needs |
|---|---|---|---|---|
| **[Graph data models](../src/knowledge_graphs/capabilities/graph_data_model/)** | | | | |
| [`property_graph_builder`](../src/knowledge_graphs/capabilities/graph_data_model/property_graph.py) | Labelled property graph | deterministic | any | nothing |
| [`rdf_graph_builder`](../src/knowledge_graphs/capabilities/graph_data_model/rdf_graph.py) | RDF triples & quads | ontology | any | nothing |
| **[Ontologies & schemas](../src/knowledge_graphs/capabilities/ontology_schema/)** | | | | |
| [`structured_ontology_proposal`](../src/knowledge_graphs/capabilities/ontology_schema/structured_ontology.py) | OWL ontologies | deterministic | csv, sql, excel | nothing |
| [`rdfs_schema_projection`](../src/knowledge_graphs/capabilities/ontology_schema/rdfs.py) | RDFS schemas | deterministic | any | nothing |
| [`skos_vocabulary_projection`](../src/knowledge_graphs/capabilities/ontology_schema/skos.py) | SKOS vocabularies & taxonomies | deterministic | any | nothing |

## 🏗️ Construct

| Implementation | Technique | Kind | Reads | Needs |
|---|---|---|---|---|
| **[End-to-end construction pipelines](../src/knowledge_graphs/capabilities/construction_pipeline/)** | | | | |
| [`evidence_first_unstructured_pipeline`](../src/knowledge_graphs/capabilities/construction_pipeline/unstructured_pipeline.py) | Pipeline orchestration | hybrid | text | nothing |
| **[Structured & semi-structured mapping](../src/knowledge_graphs/capabilities/structured_mapping/)** | | | | |
| [`csvw_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/standards.py) | Tabular data to graph (CSVW) | ontology | csv | nothing |
| [`direct_table_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/direct_table_mapper.py) | W3C direct mapping of relational data | deterministic | csv, sql, excel, xml | nothing |
| [`dotted_path_json_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | deterministic | json, api_response | nothing |
| [`event_graph_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | deterministic | event_payload, logs | nothing |
| [`html_metadata_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | rules | html, webpage | nothing |
| [`jsonld_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/jsonld_mapper.py) | JSON / XML path mapping | ontology | jsonld | nothing |
| [`jsonpath_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | deterministic | json, api_response | nothing |
| [`log_event_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/semi_structured.py) | JSON / XML path mapping | rules | logs | nothing |
| [`r2rml_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/standards.py) | R2RML / RML declarative mappings | ontology | sql | nothing |
| [`rml_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/standards.py) | R2RML / RML declarative mappings | ontology | csv, json, xml | nothing |
| [`semantic_column_profiler`](../src/knowledge_graphs/capabilities/structured_mapping/semantic_profiler.py) | Semantic table interpretation (column typing, cell linking) | deterministic | csv, sql, excel | nothing |
| [`semantic_table_mapper`](../src/knowledge_graphs/capabilities/structured_mapping/source_catalog.py) | Semantic table interpretation (column typing, cell linking) | deterministic | csv, sql, excel | nothing |
| **[Virtual knowledge graphs (OBDA)](../src/knowledge_graphs/capabilities/virtual_kg/)** | | | | |
| [`obda_virtual_graph_mapper`](../src/knowledge_graphs/capabilities/virtual_kg/obda.py) | OBDA query rewriting | ontology | sql | nothing |
| **[Entity extraction & typing](../src/knowledge_graphs/capabilities/entity_extraction/)** | | | | |
| [`spacy_ner_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/mentions.py) | Sequence-labelling NER (CRF / BERT) | nlp | text | `spacy:en_core_web_sm` |
| [`transformer_ner_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/mentions.py) | Sequence-labelling NER (CRF / BERT) | ml | text | `hf:dslim/bert-base-NER` |
| [`gazetteer_entity_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/gazetteer.py) | Rule, pattern and gazetteer extraction | rules | text | nothing |
| [`regex_entity_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/regex.py) | Rule, pattern and gazetteer extraction | rules | text | nothing |
| [`gliner_entity_extractor`](../src/knowledge_graphs/capabilities/entity_extraction/gliner.py) | Zero-shot / open-label NER (GLiNER) | ml | text | `hf:gliner-community/gliner_small-v2.5` |
| **[Relation & triple extraction](../src/knowledge_graphs/capabilities/relation_extraction/)** | | | | |
| [`gliner_relex_claim_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/model_relations.py) | Joint entity–relation (triple) extraction | ml | text | `hf:knowledgator/gliner-relex-large-v1.0` |
| [`openie_relation_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/relations.py) | Open information extraction | nlp | text | nothing |
| [`dependency_pattern_relation_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/relations.py) | Pattern-based relation extraction (lexico-syntactic, dependency paths) | rules | text | nothing |
| [`rebel_relation_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/relations.py) | Generative seq2seq extraction (REBEL-style) | ml | text | `hf:Babelscape/rebel-large` |
| [`gliner_llm_relation_typing_extractor`](../src/knowledge_graphs/capabilities/relation_extraction/relations.py) | Zero-shot and LLM relation classification | hybrid | text | `hf:gliner-community/gliner_small-v2.5`, `llm` |
| **[LLM-based KG construction](../src/knowledge_graphs/capabilities/llm_kg_construction/)** | | | | |
| [`llm_graph_extractor`](../src/knowledge_graphs/capabilities/llm_kg_construction/graph_extraction.py) | Schema/ontology-guided LLM extraction | llm | text | `llm` |
| **[Ontology learning & LLM-assisted ontology engineering](../src/knowledge_graphs/capabilities/ontology_learning/)** | | | | |
| [`llm_label_proposal`](../src/knowledge_graphs/capabilities/ontology_learning/label_proposal.py) | LLM-assisted ontology engineering | llm | text | `llm` |
| [`schema_proposal_workflow`](../src/knowledge_graphs/capabilities/ontology_learning/schema_proposal.py) | Ontology population | deterministic | csv, sql, excel | nothing |
| **[Document & multimodal ingestion](../src/knowledge_graphs/capabilities/document_ingestion/)** | | | | |
| [`sentence_chunker`](../src/knowledge_graphs/capabilities/document_ingestion/chunking.py) | Chunking & segmentation | rules | text | nothing |
| [`pdf_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | PDF & layout-aware parsing | rules | pdf | nothing |
| [`report_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | PDF & layout-aware parsing | rules | report | nothing |
| [`scientific_paper_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | PDF & layout-aware parsing | rules | scientific_paper | nothing |
| [`api_response_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | api_response | nothing |
| [`chat_transcript_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | chat_transcript | nothing |
| [`csv_loader`](../src/knowledge_graphs/capabilities/document_ingestion/csv_loader.py) | Source connectors (files, databases, APIs, messages) | deterministic | csv | nothing |
| [`email_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | email | nothing |
| [`event_payload_loader`](../src/knowledge_graphs/capabilities/document_ingestion/payload_loaders.py) | Source connectors (files, databases, APIs, messages) | deterministic | event_payload | nothing |
| [`excel_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | excel | nothing |
| [`html_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | html | nothing |
| [`json_loader`](../src/knowledge_graphs/capabilities/document_ingestion/json_loader.py) | Source connectors (files, databases, APIs, messages) | deterministic | json | nothing |
| [`jsonld_loader`](../src/knowledge_graphs/capabilities/document_ingestion/payload_loaders.py) | Source connectors (files, databases, APIs, messages) | ontology | jsonld | nothing |
| [`log_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | logs | nothing |
| [`markdown_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | markdown | nothing |
| [`sql_database_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | sql, relational_table | nothing |
| [`text_loader`](../src/knowledge_graphs/capabilities/document_ingestion/text_loader.py) | Source connectors (files, databases, APIs, messages) | deterministic | text, long_form_document | nothing |
| [`webpage_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | rules | webpage | `network` |
| [`xml_loader`](../src/knowledge_graphs/capabilities/document_ingestion/enterprise.py) | Source connectors (files, databases, APIs, messages) | deterministic | xml | nothing |
| **[Incremental & streaming construction](../src/knowledge_graphs/capabilities/incremental_construction/)** | | | | |
| [`incremental_sync_policy`](../src/knowledge_graphs/capabilities/incremental_construction/watermarks.py) | Change detection & upserts | deterministic | any | nothing |

Not implemented yet in this layer: Events, causality & temporal facts from text, Code knowledge graphs.

## 🔗 Integrate & curate

| Implementation | Technique | Kind | Reads | Needs |
|---|---|---|---|---|
| **[Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/)** | | | | |
| [`cross_encoder_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/neural_matching.py) | ML / LLM entity matching | ml | any | `hf:cross-encoder/stsb-roberta-base` |
| [`embedding_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/neural_matching.py) | ML / LLM entity matching | embedding | any | `hf:sentence-transformers/all-MiniLM-L6-v2` |
| [`probabilistic_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/probabilistic.py) | Probabilistic record linkage (Fellegi–Sunter, Splink) | ml | any | nothing |
| [`alias_table_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/matchers.py) | Deterministic and string-similarity matching | rules | any | nothing |
| [`exact_key_entity_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/exact.py) | Deterministic and string-similarity matching | deterministic | any | nothing |
| [`normalized_string_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/matchers.py) | Deterministic and string-similarity matching | rules | any | nothing |
| [`rapidfuzz_resolver`](../src/knowledge_graphs/capabilities/entity_resolution/matchers.py) | Deterministic and string-similarity matching | rules | any | nothing |
| **[Entity linking](../src/knowledge_graphs/capabilities/entity_linking/)** | | | | |
| [`dbpedia_linker`](../src/knowledge_graphs/capabilities/entity_linking/linking.py) | Candidate generation (alias / dense retrieval) | rules | any | `network` |
| [`openrefine_reconciler`](../src/knowledge_graphs/capabilities/entity_linking/linking.py) | Candidate generation (alias / dense retrieval) | human | any | `network` |
| [`wikidata_linker`](../src/knowledge_graphs/capabilities/entity_linking/linking.py) | Candidate generation (alias / dense retrieval) | rules | any | `network` |
| **[Ontology & schema matching](../src/knowledge_graphs/capabilities/ontology_matching/)** | | | | |
| [`ontology_aligner`](../src/knowledge_graphs/capabilities/ontology_matching/alignment.py) | Lexical & structural matching | rules | any | nothing |
| **[Validation & constraints](../src/knowledge_graphs/capabilities/validation_constraints/)** | | | | |
| [`confidence_threshold_validator`](../src/knowledge_graphs/capabilities/validation_constraints/validation.py) | Rule-based fact and graph validation | deterministic | any | nothing |
| [`evidence_required_validator`](../src/knowledge_graphs/capabilities/validation_constraints/validation.py) | Rule-based fact and graph validation | deterministic | any | nothing |
| [`schema_registry_validator`](../src/knowledge_graphs/capabilities/validation_constraints/validation.py) | Rule-based fact and graph validation | ontology | any | nothing |
| [`shacl_validator`](../src/knowledge_graphs/capabilities/validation_constraints/shacl.py) | SHACL shapes | ontology | any | nothing |
| **[Provenance, evidence & versioning](../src/knowledge_graphs/capabilities/provenance_versioning/)** | | | | |
| [`bitemporal_fact_store`](../src/knowledge_graphs/capabilities/provenance_versioning/bitemporal.py) | Bitemporal validity | deterministic | any | nothing |
| [`evidence_graph_builder`](../src/knowledge_graphs/capabilities/provenance_versioning/evidence_graph.py) | PROV-O provenance | deterministic | any | nothing |

Not implemented yet in this layer: Entity alignment across KGs, Quality assessment & refinement.

## 🗄️ Store & query

| Implementation | Technique | Kind | Reads | Needs |
|---|---|---|---|---|
| **[Graph databases & triple stores](../src/knowledge_graphs/capabilities/graph_storage/)** | | | | |
| [`networkx_exporter`](../src/knowledge_graphs/capabilities/graph_storage/exporters.py) | In-memory graph libraries (NetworkX, igraph) | deterministic | any | nothing |
| [`ladybug_exporter`](../src/knowledge_graphs/capabilities/graph_storage/exporters.py) | Property-graph databases (Neo4j, Memgraph, Kuzu, FalkorDB…) | deterministic | any | nothing |
| [`ladybug_ingestion_adapter`](../src/knowledge_graphs/capabilities/graph_storage/ingestion.py) | Property-graph databases (Neo4j, Memgraph, Kuzu, FalkorDB…) | deterministic | any | `ladybug` |
| [`neo4j_exporter`](../src/knowledge_graphs/capabilities/graph_storage/exporters.py) | Property-graph databases (Neo4j, Memgraph, Kuzu, FalkorDB…) | deterministic | any | nothing |
| [`neo4j_ingestion_adapter`](../src/knowledge_graphs/capabilities/graph_storage/ingestion.py) | Property-graph databases (Neo4j, Memgraph, Kuzu, FalkorDB…) | deterministic | any | `neo4j` |
| [`rdf_exporter`](../src/knowledge_graphs/capabilities/graph_storage/exporters.py) | RDF triple stores (GraphDB, Stardog, Jena, Virtuoso…) | ontology | any | nothing |
| **[Graph query languages](../src/knowledge_graphs/capabilities/graph_query/)** | | | | |
| [`ladybug_cypher_engine`](../src/knowledge_graphs/capabilities/graph_query/cypher.py) | Cypher / openCypher / ISO GQL | deterministic | any | `ladybug` |
| [`neo4j_cypher_engine`](../src/knowledge_graphs/capabilities/graph_query/cypher.py) | Cypher / openCypher / ISO GQL | deterministic | any | `neo4j` |
| [`rdflib_sparql_engine`](../src/knowledge_graphs/capabilities/graph_query/sparql.py) | SPARQL | deterministic | any | nothing |
| **[Graph algorithms & analytics](../src/knowledge_graphs/capabilities/graph_analytics/)** | | | | |
| [`pagerank_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Centrality & PageRank | ml | any | nothing |
| [`community_detection_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Community detection (Leiden/Louvain) | ml | any | nothing |
| [`connected_components_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Graph features & node embeddings (node2vec) | deterministic | any | nothing |
| [`graph_analytics_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Graph features & node embeddings (node2vec) | deterministic | any | nothing |
| [`node2vec_embedder`](../src/knowledge_graphs/capabilities/graph_analytics/node2vec.py) | Graph features & node embeddings (node2vec) | ml | any | `torch` |
| [`node_embedding_enricher`](../src/knowledge_graphs/capabilities/graph_analytics/graph_ml.py) | Graph features & node embeddings (node2vec) | deterministic | any | nothing |

Not implemented yet in this layer: Visualisation & exploration.

## 🧠 Reason & learn

| Implementation | Technique | Kind | Reads | Needs |
|---|---|---|---|---|
| **[Knowledge graph embeddings](../src/knowledge_graphs/capabilities/kg_embedding/)** | | | | |
| [`transe_embedder`](../src/knowledge_graphs/capabilities/kg_embedding/transe.py) | Translational models (TransE family) | ml | any | `pykeen` |
| **[Link prediction & KG completion](../src/knowledge_graphs/capabilities/link_prediction/)** | | | | |
| [`graphsage_link_predictor`](../src/knowledge_graphs/capabilities/link_prediction/graphsage.py) | Inductive completion (unseen entities) | ml | any | `torch`, `torch_geometric` |
| [`link_prediction_enricher`](../src/knowledge_graphs/capabilities/link_prediction/heuristics.py) | Transductive completion | deterministic | any | nothing |

Not implemented yet in this layer: Symbolic reasoning & rules, Rule mining & learning, Graph neural networks on KGs, Temporal KG reasoning, Multi-hop & complex logical query answering, Neuro-symbolic integration, KG & graph foundation models.

## ✨ Retrieve & generate

| Implementation | Technique | Kind | Reads | Needs |
|---|---|---|---|---|
| **[GraphRAG](../src/knowledge_graphs/capabilities/graphrag/)** | | | | |
| [`community_retriever`](../src/knowledge_graphs/capabilities/graphrag/communities.py) | Community-summary GraphRAG (global search) | hybrid | any | nothing |
| [`hybrid_retriever`](../src/knowledge_graphs/capabilities/graphrag/retrievers.py) | Hybrid vector + graph retrieval | hybrid | any | nothing |
| [`neo4j_vector_store_adapter`](../src/knowledge_graphs/capabilities/graphrag/vector_store.py) | Hybrid vector + graph retrieval | embedding | any | `neo4j`, `hf:sentence-transformers/all-MiniLM-L6-v2` |
| [`passage_retriever`](../src/knowledge_graphs/capabilities/graphrag/retrievers.py) | Hybrid vector + graph retrieval | embedding | any | nothing |
| [`neighbourhood_retriever`](../src/knowledge_graphs/capabilities/graphrag/retrievers.py) | Local subgraph / neighbourhood retrieval | hybrid | any | nothing |
| [`pagerank_retriever`](../src/knowledge_graphs/capabilities/graphrag/retrievers.py) | Personalised-PageRank retrieval (HippoRAG) | hybrid | any | nothing |
| **[KG question answering & text-to-query](../src/knowledge_graphs/capabilities/kgqa/)** | | | | |
| [`retrieval_answerer`](../src/knowledge_graphs/capabilities/kgqa/retrieval.py) | Retrieval-based KGQA | llm | any | `ollama` |
| [`text_to_query_answerer`](../src/knowledge_graphs/capabilities/kgqa/text_to_query.py) | Text-to-SPARQL / text-to-Cypher | llm | any | `ollama` |
| **[Hallucination detection & fact verification](../src/knowledge_graphs/capabilities/fact_verification/)** | | | | |
| [`fact_lookup_verifier`](../src/knowledge_graphs/capabilities/fact_verification/lookup.py) | Claim verification against KG | deterministic | any | nothing |
| [`grounded_text_verifier`](../src/knowledge_graphs/capabilities/fact_verification/grounding.py) | Hallucination detection & mitigation | llm | any | `ollama` |
| **[Agent memory & context graphs](../src/knowledge_graphs/capabilities/agent_memory/)** | | | | |
| [`temporal_agent_memory`](../src/knowledge_graphs/capabilities/agent_memory/memory.py) | Temporal memory graphs (Graphiti/Zep) | hybrid | any | `ollama` |
| **[Graph tools for agents (MCP & frameworks)](../src/knowledge_graphs/capabilities/agent_tool_interface/)** | | | | |
| [`graph_mcp_server`](../src/knowledge_graphs/capabilities/agent_tool_interface/server.py) | MCP servers for graphs | deterministic | any | nothing |
| [`graph_toolbox`](../src/knowledge_graphs/capabilities/agent_tool_interface/toolbox.py) | MCP servers for graphs | deterministic | any | nothing |

Not implemented yet in this layer: LLM reasoning on graphs, Knowledge-enhanced & knowledge-edited LLMs, Graph-to-text generation.

## 📊 Evaluate

| Implementation | Technique | Kind | Reads | Needs |
|---|---|---|---|---|
| **[Open & reference knowledge graphs](../src/knowledge_graphs/capabilities/open_knowledge_graphs/)** | | | | |
| [`wikidata_slice`](../src/knowledge_graphs/capabilities/open_knowledge_graphs/wikidata.py) | Wikidata | deterministic | any | nothing |
| **[Benchmarks & datasets](../src/knowledge_graphs/capabilities/benchmark_datasets/)** | | | | |
| [`construction_benchmark_loader`](../src/knowledge_graphs/capabilities/benchmark_datasets/construction.py) | Construction / extraction benchmarks | deterministic | any | nothing |
| **[Evaluation metrics & methodology](../src/knowledge_graphs/capabilities/evaluation_metrics/)** | | | | |
| [`claim_evaluation_suite`](../src/knowledge_graphs/capabilities/evaluation_metrics/claim_evaluations.py) | Knowledge graph quality and construction metrics | deterministic | any | nothing |
| [`construction_metrics_evaluator`](../src/knowledge_graphs/capabilities/evaluation_metrics/construction_metrics.py) | Knowledge graph quality and construction metrics | deterministic | any | nothing |
| [`knowledge_graph_quality_evaluator`](../src/knowledge_graphs/capabilities/evaluation_metrics/quality_gates.py) | Knowledge graph quality and construction metrics | deterministic | any | nothing |
| [`schema_quality_evaluator`](../src/knowledge_graphs/capabilities/evaluation_metrics/schema_quality.py) | Knowledge graph quality and construction metrics | deterministic | any | nothing |
| [`intended_use_metrics_evaluator`](../src/knowledge_graphs/capabilities/evaluation_metrics/intended_use_metrics.py) | RAG / LLM-as-judge evaluation | deterministic | any | nothing |
| [`ranking_metrics`](../src/knowledge_graphs/capabilities/evaluation_metrics/ranking.py) | Ranking metrics (MRR, Hits@k) | deterministic | any | nothing |

## 🏛️ Operate & govern

| Implementation | Technique | Kind | Reads | Needs |
|---|---|---|---|---|
| **[Semantic layer, enterprise KG & governance](../src/knowledge_graphs/capabilities/semantic_layer_governance/)** | | | | |
| [`dcat_catalogue`](../src/knowledge_graphs/capabilities/semantic_layer_governance/catalogue.py) | Data catalogues & metadata (DCAT) | deterministic | any | nothing |
| [`policy_guard`](../src/knowledge_graphs/capabilities/semantic_layer_governance/policies.py) | Data governance & policies | rules | any | nothing |
| [`business_semantic_layer`](../src/knowledge_graphs/capabilities/semantic_layer_governance/terms.py) | Ontology-backed semantic layer | ontology | any | nothing |
| [`semantic_layer_answerer`](../src/knowledge_graphs/capabilities/semantic_layer_governance/questions.py) | Ontology-backed semantic layer | llm | any | `ollama` |
| **[Privacy, security & federated KGs](../src/knowledge_graphs/capabilities/privacy_federation/)** | | | | |
| [`role_graph_view`](../src/knowledge_graphs/capabilities/privacy_federation/access.py) | Access control & policies | rules | any | nothing |
| [`pii_redaction_policy`](../src/knowledge_graphs/capabilities/privacy_federation/pii.py) | Privacy preservation & PII | rules | any | nothing |
| **[Human-in-the-loop curation](../src/knowledge_graphs/capabilities/human_review/)** | | | | |
| [`human_review_queue`](../src/knowledge_graphs/capabilities/human_review/review_queue.py) | Review queues and adjudication | human | any | nothing |

<!-- pager -->

---

← [🔤 Glossary](glossary.md) · ↑ [🧩 Concepts & techniques](../catalog/generated/landscape.md)

<!-- /pager -->
