"""Standards-based RDF, JSON-LD, and virtual KG mapping adapters."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from knowledge_graphs.common.templates import render_template
from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EvidenceRef,
    GraphFact,
    JsonDict,
    SourceRecord,
)


@dataclass(frozen=True, slots=True)
class OBDAPredicateMapping:
    """Virtual predicate mapping used by the lightweight OBDA rewriter."""

    predicate_iri: str
    table: str
    subject_template: str
    object_column: str | None = None
    object_template: str | None = None
    object_is_iri: bool = False
    subject_alias: str = "s"
    object_alias: str = "o"


@dataclass(frozen=True, slots=True)
class OBDARewritePlan:
    """Rewritten SQL plan for one SPARQL-like triple pattern."""

    predicate_iri: str
    sql: str
    variables: list[str] = field(default_factory=list)
    mapping: JsonDict = field(default_factory=dict)


@variant(
    "virtual_kg",
    "obda_rewriting",
    name="obda_virtual_graph_mapper",
    role="mapper",
    kind="ontology",
    inputs=('sql',),
    sources=[
        "s3fdf9f78807",  # FHIR-Ontop-OMOP: Building clinical knowledge graphs in FHIR RDF with the OMOP Common data Model (2022)
        "s18179f2be12",  # The Virtual Knowledge Graph System Ontop (Extended Abstract) (2020)
        "sc841acce347",  # Accessing scientific data through knowledge graphs with Ontop (2021)
    ],
)
class OBDAVirtualGraphMapper:
    """Lightweight OBDA/virtual KG query rewriter for mapped triple patterns."""

    name = "obda_virtual_graph_mapper"
    technique = "obda_virtual_knowledge_graph_query_rewriting"

    def __init__(self, mappings: list[OBDAPredicateMapping] | None = None) -> None:
        self.mappings = mappings or []

    def rewrite_select(self, sparql: str) -> list[OBDARewritePlan]:
        """Rewrite basic SPARQL triple patterns into SQL SELECT plans."""

        patterns = _sparql_triple_patterns(sparql)
        plans: list[OBDARewritePlan] = []
        for subject, predicate, obj in patterns:
            mapping = self._mapping_for(predicate)
            if mapping is None:
                continue
            variables = [value[1:] for value in (subject, obj) if value.startswith("?")]
            sql = _obda_sql_for_pattern(mapping, subject, obj)
            plans.append(
                OBDARewritePlan(
                    predicate_iri=mapping.predicate_iri,
                    sql=sql,
                    variables=variables,
                    mapping={
                        "table": mapping.table,
                        "subject_template": mapping.subject_template,
                        "object_column": mapping.object_column,
                        "object_template": mapping.object_template,
                        "object_is_iri": mapping.object_is_iri,
                    },
                )
            )
        return plans

    def map_source(self, source: SourceRecord) -> ConstructionBatch:
        """Materialize configured predicate mappings from already-loaded rows."""

        if not self.mappings:
            raise AdapterNotConfigured("OBDA virtual mapper requires predicate mappings.")
        facts: list[GraphFact] = []
        for row_index, row in enumerate(source.records):
            evidence = EvidenceRef.build(
                source,
                location={"kind": "obda_row", "row_index": row_index},
                text=repr(row),
                metadata={"standard": "OBDA"},
            )
            for mapping in self.mappings:
                subject = render_template(mapping.subject_template or "", row.get)
                obj = render_template(mapping.object_template, row.get) if mapping.object_template else row.get(mapping.object_column or "")
                if not subject or obj in (None, ""):
                    continue
                facts.append(
                    GraphFact.build(
                        subject=subject,
                        predicate=mapping.predicate_iri,
                        object=str(obj),
                        evidence=[evidence],
                        extractor_name=self.name,
                        technique=self.technique,
                        properties={
                            "rdf_object_type": "iri" if mapping.object_is_iri else "literal",
                            "standard": "OBDA",
                            "virtual_mapping_table": mapping.table,
                        },
                    )
                )
        return ConstructionBatch(
            source_records=[source],
            facts=facts,
            metadata={"mapper": self.name, "standard": "OBDA", "generated_facts": len(facts)},
        )

    def _mapping_for(self, predicate: str) -> OBDAPredicateMapping | None:
        normalized = predicate.strip("<>")
        for mapping in self.mappings:
            if mapping.predicate_iri == normalized:
                return mapping
        return None


_SPARQL_TRIPLE_RE = re.compile(
    r"(?P<s>\?\w+|<[^>]+>)\s+(?P<p><[^>]+>)\s+(?P<o>\?\w+|<[^>]+>|\"[^\"]+\")\s*\.",
    flags=re.MULTILINE,
)


def _sparql_triple_patterns(sparql: str) -> list[tuple[str, str, str]]:
    return [
        (match.group("s"), match.group("p"), match.group("o"))
        for match in _SPARQL_TRIPLE_RE.finditer(sparql)
    ]


def _obda_sql_for_pattern(mapping: OBDAPredicateMapping, subject: str, obj: str) -> str:
    selects: list[str] = []
    where: list[str] = []
    if subject.startswith("?"):
        selects.append(f"{_template_sql(mapping.subject_template)} AS {subject[1:]}")
    else:
        where.append(f"{_template_sql(mapping.subject_template)} = {_sql_string(subject.strip('<>'))}")
    object_sql = _template_sql(mapping.object_template) if mapping.object_template else mapping.object_column or "NULL"
    if obj.startswith("?"):
        selects.append(f"{object_sql} AS {obj[1:]}")
    else:
        object_value = obj.strip("<>\"")
        where.append(f"{object_sql} = {_sql_string(object_value)}")
    select_clause = ", ".join(selects) if selects else "1"
    where_clause = f" WHERE {' AND '.join(where)}" if where else ""
    return f"SELECT {select_clause} FROM {mapping.table}{where_clause}"  # noqa: S608 (values go through _sql_string)


def _sql_string(value: str) -> str:
    """A value as an SQL string literal: a quote inside it is doubled, so a query cannot end the string early."""
    return "'" + value.replace("'", "''") + "'"


def _template_sql(template: str | None) -> str:
    if not template:
        return "NULL"
    pieces: list[str] = []
    last = 0
    for match in re.finditer(r"{([^{}]+)}", template):
        literal = template[last : match.start()]
        if literal:
            pieces.append(_sql_string(literal))
        pieces.append(str(match.group(1)))
        last = match.end()
    tail = template[last:]
    if tail:
        pieces.append(_sql_string(tail))
    return " || ".join(pieces) if pieces else _sql_string(template)


__all__ = [
    "OBDAPredicateMapping",
    "OBDARewritePlan",
    "OBDAVirtualGraphMapper",
]
