from pathlib import Path

import pytest

from knowledge_graphs.research.docx_index import (
    appendix_code,
    heading_count,
    heading_name,
    read_appendix,
)

from .docx_builder import write_appendix


@pytest.mark.parametrize(
    ("text", "count", "name"),
    [
        ("LinkedIn posts (2,141)", 2141, "LinkedIn posts"),
        ("2026 (5,373 papers)", 5373, "2026"),
        ("Topical index (1,857 papers across 50 subtopics)", 1857, "Topical index"),
        ("Year not recorded", None, "Year not recorded"),
    ],
)
def test_heading_count_and_name(text, count, name):
    assert heading_count(text) == count
    assert heading_name(text) == name


def test_appendix_code_from_file_name():
    assert appendix_code(Path("Appendix A1  Knowledge Graph Papers, 2025–2027.docx")) == "A1"
    assert appendix_code(Path("Appendix D  Blogs.docx")) == "D"
    assert appendix_code(Path("notes.docx")) == "notes"


def test_title_intro_entries_and_urls(tmp_path):
    path = write_appendix(tmp_path / "Appendix C  Posts.docx", [
        ("title", "Appendix C — Social posts"),
        ("intro", "Every post we found."),
        ("heading", "LinkedIn posts (2)"),
        ("entry", "Post one · Ada", "https://linkedin.com/1"),
        ("entry", "Post two · Bob", "https://linkedin.com/2"),
    ])
    index = read_appendix(path)
    assert (index.appendix, index.title, index.intro) == ("C", "Appendix C — Social posts", "Every post we found.")
    assert [(e.text, e.url, e.section, e.position) for e in index.entries] == [
        ("Post one · Ada", "https://linkedin.com/1", ("LinkedIn posts",), 0),
        ("Post two · Bob", "https://linkedin.com/2", ("LinkedIn posts",), 1),
    ]
    assert index.sections == {("LinkedIn posts",): 2}


def test_nesting_is_recovered_from_declared_counts(tmp_path):
    path = write_appendix(tmp_path / "Appendix A1  Papers.docx", [
        ("title", "Papers"),
        ("heading", "Topical index (3 papers across 2 subtopics)"),
        ("heading", "Topic: rdf (2)"),
        ("entry", "Paper a", "https://x.org/a"),
        ("entry", "Paper b", "https://x.org/b"),
        ("heading", "Topic: owl (1)"),
        ("entry", "Paper c", "https://x.org/c"),
        ("heading", "2026 (1 papers)"),
        ("entry", "Paper d", "https://x.org/d"),
    ])
    sections = [e.section for e in read_appendix(path).entries]
    assert sections == [
        ("Topical index", "Topic: rdf"),
        ("Topical index", "Topic: rdf"),
        ("Topical index", "Topic: owl"),
        ("2026",),
    ]


def test_sibling_family_survives_a_deduplicated_parent_count(tmp_path):
    # The parent declares 3 unique repos, but its topics list 4 (one repo appears twice).
    path = write_appendix(tmp_path / "Appendix B  Repos.docx", [
        ("title", "Repos"),
        ("heading", "Wider ecosystem by topic (3)"),
        ("heading", "Topic: rdf (2)"),
        ("entry", "r1", "https://github.com/a/1"),
        ("entry", "r2", "https://github.com/a/2"),
        ("heading", "Topic: sparql (2)"),
        ("entry", "r2", "https://github.com/a/2"),
        ("entry", "r3", "https://github.com/a/3"),
        ("heading", "GitHub pages surfaced by web search (1)"),
        ("entry", "page", "https://github.com/a/4"),
    ])
    sections = [e.section for e in read_appendix(path).entries]
    assert sections[2:4] == [("Wider ecosystem by topic", "Topic: sparql")] * 2
    assert sections[4] == ("GitHub pages surfaced by web search",)
