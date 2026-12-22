"""``kgqa``: answer questions from a knowledge graph, with the query or the facts each answer rests on.

Every method implements :class:`~knowledge_graphs.capabilities.kgqa.port.QuestionAnswerer`
and may say that the graph does not hold the answer.
"""

from knowledge_graphs.capabilities.kgqa.port import Answer, Attempt, QuestionAnswerer

__all__ = ["Answer", "Attempt", "QuestionAnswerer"]
