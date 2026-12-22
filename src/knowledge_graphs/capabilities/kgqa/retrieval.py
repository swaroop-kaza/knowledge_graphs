"""Answer a question from the facts and passages a retriever finds for it."""

from __future__ import annotations

import re

from knowledge_graphs.capabilities.graphrag.context import FactStyle, write_context
from knowledge_graphs.capabilities.graphrag.port import Context, GraphRetriever
from knowledge_graphs.capabilities.kgqa.port import Answer
from knowledge_graphs.common.text import words
from knowledge_graphs.core.registry import variant
from knowledge_graphs.llm import LLM
from knowledge_graphs.llm.types import OutputError


@variant(
    "kgqa",
    "ir_kgqa",
    name="retrieval_answerer",
    role="question_answerer",
    kind="llm",
    requires=("ollama",),
    sources=[
        "scdb377191c1",  # ARUQULA - An LLM based Text2SPARQL Approach using ReAct and Knowledge Graph Exploration Utilities (2025)
        "sd3dbf10cef9",  # UniKGQA: Unified Retrieval and Reasoning for Solving Multi-hop Question Answering Over Knowledge  (2022)
    ],
)
class RetrievalAnswerer:
    """A language model reads what the retriever found and copies the answer out of it.

    Every part of the answer is then looked up in the text the model was given, and an
    answer with a part that is not there is refused. So this suits questions whose answer is
    written down somewhere; to count or compare, use ``text_to_query_answerer``.
    """

    name = "retrieval_answerer"

    def __init__(
        self, retriever: GraphRetriever, llm: LLM, *, style: FactStyle = "sentences", max_tokens: int = 1500,
    ) -> None:
        self.retriever = retriever
        self.llm = llm
        self.style = style
        self.max_tokens = max_tokens

    def answer(self, question: str) -> Answer:
        context = self.retriever.retrieve(question)
        written = write_context(context, style=self.style, max_tokens=self.max_tokens)
        if not written.citations:
            return Answer(question, "unanswerable", reason="nothing in the graph bears on this question")
        try:
            reply = self.llm.ask("answer_from_context", context=written.text, question=question).value
        except OutputError as unusable:
            return Answer(question, "failed", reason=str(unusable))
        if reply is None:
            return Answer(question, "unanswerable", reason="what was retrieved does not say")
        texts = {item: text for item, text in _texts(context).items() if item in written.citations.values()}
        rows, evidence = [], dict[str, None]()
        parts = dict.fromkeys(part.strip() for part in str(reply).split(";"))
        nothing = self.llm.prompt("answer_from_context").output.none
        for part in (part for part in parts if part and part != nothing):  # small models add "NONE" to a right answer
            holding = [item for item, text in texts.items() if _contains(text, part)]
            if not holding:
                return Answer(question, "failed", reason=f"the answer {part!r} is not in what was retrieved")
            rows.append((part,))
            evidence |= dict.fromkeys(holding)
        if not rows:
            return Answer(question, "unanswerable", reason="what was retrieved does not say")
        return Answer(question, "answered", tuple(rows), evidence=tuple(evidence))


def _texts(context: Context) -> dict[str, str]:
    return {
        **{fact.fact_id: fact.sentence() for fact in context.facts},
        **{passage.passage_id: passage.text for passage in context.passages},
        **{summary.summary_id: summary.text for summary in context.summaries},
    }


def _contains(text: str, part: str) -> bool:
    """Whether the words of ``part`` stand together in ``text``, whatever the case and punctuation."""

    asked = [word.casefold() for word in words(re.sub(r"\[\d+\]", "", part))]
    there = [word.casefold() for word in words(text)]
    return bool(asked) and any(there[place : place + len(asked)] == asked for place in range(len(there)))


__all__ = ["RetrievalAnswerer"]
