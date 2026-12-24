"""``question_answering``: does a graph help a language model answer (Q1)?

One model answers every question. What differs is what it is given to read: nothing, the
passages closest in meaning, or what a retriever found through a graph. All of them get the
same number of tokens to fill, and search the same pool: the paragraphs of every question of
the run, so that most of them have nothing to do with the question asked.

Two graphs are compared. ``gold`` holds the dataset's own facts about the things the pool is
about, which no extractor would get all right: it shows what a graph can do at best. The other
is built from the paragraphs by an extractor of the library.
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.benchmarks.tasks.base import (
    Answer,
    CardTask,
    Group,
    Scored,
    Split,
    TechniqueCheck,
    card_groups,
    check_llm,
    check_variant,
    construct,
    llm_settings,
    ready,
    variant_for,
)
from knowledge_graphs.capabilities.benchmark_datasets import (
    QuestionItem,
    load_cards,
    load_items,
)
from knowledge_graphs.capabilities.entity_resolution.exact import ExactKeyEntityResolver
from knowledge_graphs.capabilities.evaluation_metrics.retrieval_metrics import (
    QUESTION_MEASURE,
    answer_scores,
    answer_words,
    evidence_found,
)
from knowledge_graphs.capabilities.graph_data_model.property_graph import PropertyGraphBuilder
from knowledge_graphs.capabilities.graphrag.context import write_context
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.graphrag.port import Context, GraphRetriever, Passage
from knowledge_graphs.capabilities.kgqa.retrieval import RetrievalAnswerer
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    SourceRecord,
    canonical_sha256,
    stable_id,
)
from knowledge_graphs.llm import LLM
from knowledge_graphs.runtime.logs import step
from knowledge_graphs.runtime.model_contracts import (
    ModelNotAvailable,
    load_sentence_transformer,
    local_snapshot,
)

log = logging.getLogger("knowledge_graphs.benchmarks")

MODEL_ALONE = "model_alone"
"""The technique that reads nothing: what the model answers from memory."""
KINDS = ("compositional", "inference", "comparison", "bridge_comparison")
MOMENTS = frozenset({"date of birth", "date of death", "publication date", "inception"})
"""Relations whose object is a date: a value of the thing, not a thing of its own."""
OWN_SETTINGS = ("reader", "encoder", "graph", "max_tokens", "style")
"""What an entry's config says about the setup; everything else in it goes to the retriever."""

Triple = tuple[str, str, str]


@dataclass(frozen=True)
class Pool:
    """Every paragraph the questions of a run come with, once each, and the dataset's facts about their titles."""

    sources: tuple[SourceRecord, ...]
    titles: Mapping[str, str]
    facts: tuple[Triple, ...]

    @classmethod
    def of(cls, asked: Iterable[QuestionItem], everything: Iterable[QuestionItem]) -> Pool:
        paragraphs = dict.fromkeys(paragraph for item in asked for paragraph in item.paragraphs)
        sources = {paragraph: SourceRecord.from_text(f"{paragraph.title}\n{paragraph.text}", source_name=f"wikipedia://{paragraph.title}")
                   for paragraph in paragraphs}
        about = {_same(_bare(paragraph.title)) for paragraph in paragraphs}
        facts = dict.fromkeys(fact for item in everything for fact in item.facts if _same(fact[0]) in about)
        return cls(tuple(sources.values()), {source.source_id: paragraph.title for paragraph, source in sources.items()}, tuple(facts))


def gold_graph(facts: Iterable[Triple]) -> PropertyGraph:
    """The dataset's facts as a graph: things with one name are one thing, and dates are values."""

    names: dict[tuple[str, ...], str] = {}
    values: dict[tuple[str, ...], dict[str, Any]] = {}
    edges: dict[str, PropertyEdge] = {}

    def node(name: str) -> str:
        names.setdefault(_same(name), name)
        return stable_id("entity", *_same(name))

    for subject, relation, object_ in facts:
        start = node(subject)
        if relation in MOMENTS:
            values.setdefault(_same(subject), {})[relation] = object_
        else:
            edge = PropertyEdge(edge_id=stable_id("fact", start, relation, node(object_)), source_id=start,
                                target_id=node(object_), type=relation, properties={"name": relation})
            edges[edge.edge_id] = edge
    nodes = [PropertyNode(node_id=node(name), labels=["Entity"], properties={"name": name, **values.get(key, {})})
             for key, name in names.items()]
    return PropertyGraph(nodes=nodes, edges=list(edges.values()))


def graph_from_texts(sources: Sequence[SourceRecord], extract: Callable[[SourceRecord], ConstructionBatch]) -> PropertyGraph:
    """What an extractor finds in each paragraph, joined where the names are the same."""

    batches = [extract(source) for source in sources]
    found = ConstructionBatch(source_records=list(sources), entities=[entity for batch in batches for entity in batch.entities],
                              relations=[relation for batch in batches for relation in batch.relations])
    return PropertyGraphBuilder().build(ExactKeyEntityResolver(allow_cross_source_name_fallback=True).resolve(found),
                                        include_fact_nodes=False)


class _Vectors:
    """An encoder that encodes each text once, however many indexes hold it."""

    def __init__(self, encoder: Any) -> None:
        self._encoder, self._known = encoder, dict[str, Any]()

    def encode(self, texts: Sequence[str]) -> list[Any]:
        if new := [text for text in dict.fromkeys(texts) if text not in self._known]:
            self._known |= dict(zip(new, self._encoder.encode(new), strict=True))
        return [self._known[text] for text in texts]


class _Kept:
    """A retriever that remembers what it found last, so that it can be scored beside the answer."""

    def __init__(self, retriever: GraphRetriever) -> None:
        self.name, self.retriever = retriever.name, retriever
        self.found: Context | None = None

    def retrieve(self, question: str) -> Context:
        self.found = self.retriever.retrieve(question)
        return self.found


class QuestionAnswering(CardTask):
    techniques = ("graphrag", ("graph_retriever",))
    name = "question_answering"
    measure = QUESTION_MEASURE
    shown = ("exact_match", "evidence_found", "answered", "prompt_tokens", "median_ms")
    cost_label = "s per question"

    def __init__(self, model: Callable[..., Any] = LLM, encoder: Callable[[str], Any] = load_sentence_transformer) -> None:
        self._model, self._encoder = model, encoder
        self._vectors: dict[str, _Vectors] = {}
        self._pool = Pool((), {}, ())
        self._questions: list[str] = []
        self._indexes: dict[str, KnowledgeIndex] = {}

    def check(self, entry: TechniqueEntry) -> TechniqueCheck:
        """The model that answers, the retriever with its encoder, and the extractor that builds its graph."""

        checks = [check_llm(entry.name, entry.config.get("reader", {}))]
        if entry.registered != MODEL_ALONE:
            checks.append(super().check(entry))
            checks.append(_check_encoder(entry))
        if extractor := _extractor(entry.config):
            checks.append(check_variant(TechniqueEntry(name=extractor["extractor"]), "relation_extraction", ("extractor",)))
        return TechniqueCheck(entry.name, {name: revision for check in checks for name, revision in check.models.items()},
                              [problem for check in checks for problem in check.problems])

    def groups(self, spec: BenchmarkSpec, split: Split, root: Path) -> list[Group]:
        """As many questions of each kind, decided on together: every kind needs more than one text.

        Yes and no stand in no text, and the answerer only copies what does: those questions are left out.
        """

        (questions,) = card_groups(spec.model_copy(update={"items": None, "skip": None}), split, root)
        usable = [item for item in questions.items if item.answer.casefold() not in ("yes", "no")]
        asked = [item for kind in KINDS for item in spec.chosen([item for item in usable if item.kind == kind], split)]
        card = load_cards(root)[spec.data[0].id, spec.data[0].version]
        everything = [item for item in load_items(card, root) if isinstance(item, QuestionItem)]
        self._pool, self._indexes, self._vectors = Pool.of(asked, everything), {}, {}
        self._questions = [item.question for item in asked]
        return [Group("several_steps", asked, questions.source)]

    def open(self, entry: TechniqueEntry, spec: BenchmarkSpec) -> AbstractContextManager[Answer]:
        config = dict(entry.config)
        llm = self._model(**llm_settings(config["reader"]))
        llm.ask("answer_from_memory", question="What is the capital of France?")  # loads the model before anything is timed
        if entry.registered == MODEL_ALONE:
            return ready(lambda group: [self._from_memory(llm, item) for item in group.items])
        index = self._index(config.get("graph", "none"), config["encoder"])
        retriever = _Kept(variant_for(entry.registered, *self.techniques).factory(
            index, **{key: value for key, value in config.items() if key not in OWN_SETTINGS}))
        style, max_tokens = config.get("style", "sentences"), int(config["max_tokens"])
        answerer = RetrievalAnswerer(retriever, llm, style=style, max_tokens=max_tokens)

        def answer(item: QuestionItem) -> Scored:
            started, error, text, status = time.perf_counter(), None, "", "failed"
            retriever.found = None
            try:
                reply = answerer.answer(item.question)
                status, text = reply.status, reply.text if reply.status == "answered" else ""
            except Exception as exc:  # noqa: BLE001 - no answer, whatever the reason
                error = f"{type(exc).__name__}: {exc}"[:300]
            ms = 1000 * (time.perf_counter() - started)
            context = retriever.found or Context(item.question, retriever.name)
            written = write_context(context, style=style, max_tokens=max_tokens)
            return self._result(item, text, status, self._evidence(item, context, set(written.citations.values())), written.tokens, ms, error)

        return ready(lambda group: [answer(item) for item in group.items])

    def cost(self, group: Group, seconds: float) -> float:
        return seconds / max(1, len(group.items))

    def item_record(self, item: QuestionItem) -> dict[str, Any]:
        return {"item_id": item.item_id, "kind": item.kind}

    def _from_memory(self, llm: Any, item: QuestionItem) -> Scored:
        started, error, said = time.perf_counter(), None, None
        try:
            said = llm.ask("answer_from_memory", question=item.question).value
        except Exception as exc:  # noqa: BLE001 - no answer, whatever the reason
            error = f"{type(exc).__name__}: {exc}"[:300]
        ms = 1000 * (time.perf_counter() - started)
        return self._result(item, str(said or ""), "failed" if error else "answered" if said else "unanswerable", 0.0, 0, ms, error)

    @staticmethod
    def _result(item: QuestionItem, said: str, status: str, evidence: float, tokens: int, ms: float, error: str | None) -> Scored:
        exact, f1 = answer_scores(said, item.answer)
        return Scored((f1, exact, evidence, float(status == "answered"), float(tokens), ms), {"said": said, "status": status}, error)

    def _evidence(self, item: QuestionItem, context: Context, given: set[str]) -> float:
        """The share of the gold facts the model could read: as a fact, or in the paragraph about their subject."""

        return evidence_found(
            [(_title_of(subject, item.supporting), relation, object_) for subject, relation, object_ in item.facts],
            titles=[self._pool.titles[passage.passage_id] for passage in context.passages if passage.passage_id in given],
            facts=[(_title_of(fact.subject, item.supporting), fact.object) for fact in context.facts if fact.fact_id in given],
        )

    def _index(self, graph: Any, encoder: str) -> KnowledgeIndex:
        """The pool with one of its graphs, built once for every technique that uses it."""

        key = canonical_sha256([graph, encoder])
        if key not in self._indexes:
            with step(log, "build the graph", graph=graph if isinstance(graph, str) else graph["extractor"],
                      paragraphs=len(self._pool.sources)) as built:
                made = self._graph(graph)
                if encoder not in self._vectors:
                    self._vectors[encoder] = _Vectors(self._encoder(encoder))
                    self._vectors[encoder].encode(self._questions)
                index = KnowledgeIndex(made, map(Passage.from_source, self._pool.sources), encoder=self._vectors[encoder])
                # Everything is encoded before the first question, the questions too. No question pays for it, and the
                # encoder does not run beside the model that answers, where full GPU memory would spoil its vectors.
                index.closest("warm-up", {**index.passage_texts, **{key: fact.sentence() for key, fact in index.facts.items()}})
                index.seeds("")  # and so are the entities, which are compared when a question names none
                built.update(entities=len(index.graph.nodes), facts=len(index.facts))
            self._indexes[key] = index
        return self._indexes[key]

    def _graph(self, graph: Any) -> PropertyGraph:
        if graph == "none":
            return PropertyGraph(nodes=[], edges=[])
        if graph == "gold":
            return gold_graph(self._pool.facts)
        extractor = construct(variant_for(graph["extractor"], "relation_extraction", ("extractor",)).factory, graph.get("config", {}))
        return graph_from_texts(self._pool.sources, extractor.extract)


def _extractor(config: Mapping[str, Any]) -> Mapping[str, Any] | None:
    graph = config.get("graph")
    return graph if isinstance(graph, Mapping) else None


def _check_encoder(entry: TechniqueEntry) -> TechniqueCheck:
    encoder = str(entry.config.get("encoder"))
    try:
        return TechniqueCheck(entry.name, {encoder: local_snapshot(encoder).name})
    except (ModelNotAvailable, OSError, ValueError) as exc:
        return TechniqueCheck(entry.name, problems=[str(exc)])


def _bare(title: str) -> str:
    """A title as the facts write it: without what tells it from others of its name, "Salt (2010 film)"."""

    return re.sub(r"\s*\([^()]*\)$", "", title)


def _title_of(name: str, titles: Sequence[str]) -> str:
    """The one of a question's supporting titles that is about ``name``, or the name itself."""

    return next((title for title in titles if _same(_bare(title)) == _same(_bare(name))), name)


def _same(name: str) -> tuple[str, ...]:
    """What two spellings of one name have in common: "The Little Shop of Horrors", "the little shop of horrors"."""

    return tuple(answer_words(name))


__all__ = ["KINDS", "MODEL_ALONE", "Pool", "QuestionAnswering", "gold_graph", "graph_from_texts"]
