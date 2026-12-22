"""Standards-based RDF, JSON-LD, and virtual KG mapping adapters."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from urllib.parse import quote, unquote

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
    """Lightweight OBDA/virtual KG query rewriter for mapped triple patterns.

    Each plan answers one triple pattern, with the rows the materialised graph would give.
    Patterns are not joined, and one whose predicate has no mapping gets no plan.
    """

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
    """The rows of one triple pattern, equal to asking the graph :meth:`map_source` builds.

    A row with a missing value makes no triple, and a graph holds a triple once, hence
    the first conditions and DISTINCT.
    """

    subject_sql = _template_sql(mapping.subject_template)
    object_sql = _template_sql(mapping.object_template) if mapping.object_template else _text_sql(mapping.object_column)
    columns = _TEMPLATE_COLUMN_RE.findall(mapping.subject_template)
    columns += _TEMPLATE_COLUMN_RE.findall(mapping.object_template) if mapping.object_template else [mapping.object_column]
    where = [f"COALESCE({_text_sql(column)}, '') <> ''" for column in dict.fromkeys(columns)]
    selects: list[str] = []
    if subject.startswith("?"):
        selects.append(f"{subject_sql} AS {subject[1:]}")
    else:
        where.append(_equals_template(mapping.subject_template, subject[1:-1]))
    if obj.startswith("?"):
        selects.append(f"{object_sql} AS {obj[1:]}")
    elif obj.startswith("<") != mapping.object_is_iri:
        where.append("1 = 0")  # an IRI never equals a literal
    elif mapping.object_template:
        where.append(_equals_template(mapping.object_template, obj[1:-1]))
    else:
        where.append(f"{object_sql} = {_sql_string(obj[1:-1])}")
    select_clause = ", ".join(selects) if selects else "1"
    return f"SELECT DISTINCT {select_clause} FROM {mapping.table} WHERE {' AND '.join(where)}"  # noqa: S608 (values go through _sql_string)


_TEMPLATE_COLUMN_RE = re.compile(r"{([^{}]+)}")
# What percent-encoding changes, "%" first so that no code is encoded again. SQL has no function for this,
# so in a returned IRI letters outside ASCII stay as they are, while map_source encodes them.
# These are 29 nested calls and SQLite 3.45 parses 30, so there the SQL cannot also go inside a subquery.
_ENCODED_CHARACTERS = "%" + "".join(char for char in map(chr, range(32, 127)) if quote(char, safe="") != char and char != "%")


def _sql_string(value: str) -> str:
    """A value as an SQL string literal: a quote inside it is doubled, so a query cannot end the string early."""
    return "'" + value.replace("'", "''") + "'"


def _text_sql(column: str | None) -> str:
    """A column as text, which is what a graph holds: the number 7 is "7", and not equal to "007"."""
    return f"CAST({column or 'NULL'} AS VARCHAR)"


def _template_sql(template: str) -> str:
    """The SQL twin of :func:`~knowledge_graphs.common.templates.render_template`."""

    pieces: list[str] = []
    for index, part in enumerate(_TEMPLATE_COLUMN_RE.split(template)):  # text, column, text, column, … text
        if index % 2:
            value = _text_sql(part)
            for char in _ENCODED_CHARACTERS:
                value = f"REPLACE({value}, {_sql_string(char)}, '{quote(char, safe='')}')"
            pieces.append(value)
        elif part:
            pieces.append(_sql_string(part))
    return " || ".join(pieces) or "''"


def _equals_template(template: str, value: str) -> str:
    """The condition under which ``template`` renders to ``value``, on the columns themselves.

    Encoding every row to compare it would be slow, and too deeply nested for SQLite.
    """

    readings = [" AND ".join(f"{_text_sql(column)} = {_sql_string(text)}" for column, text in reading) or "1 = 1"
                for reading in _readings(_TEMPLATE_COLUMN_RE.split(template), value)]
    return f"({' OR '.join(readings)})" if readings else "1 = 0"


def _readings(parts: list[str], value: str) -> Iterator[tuple[tuple[str, str], ...]]:
    """Every way to split ``value`` into the columns of a template; ``{a}-{b}`` can have several."""

    literal, *rest = parts
    if not value.startswith(literal):
        return
    value = value[len(literal):]
    if not rest:
        if not value:
            yield ()
        return
    column, *rest = rest
    for end in range(1, len(value) + 1):
        text = unquote(value[:end])
        if quote(text, safe="") == value[:end]:
            for others in _readings(rest, value[end:]):
                yield ((column, text), *others)


__all__ = [
    "OBDAPredicateMapping",
    "OBDARewritePlan",
    "OBDAVirtualGraphMapper",
]
