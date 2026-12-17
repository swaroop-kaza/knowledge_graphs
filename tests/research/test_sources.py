from knowledge_graphs.research.docx_index import IndexEntry
from knowledge_graphs.research.sources import (
    build_sources,
    channel_for,
    merge,
    normalise_url,
    parse_entry,
    source_id,
)


def entry(appendix, section, text, url="https://example.org/x"):
    return IndexEntry(appendix, tuple(section), 0, text, url)


def test_normalise_url_drops_noise_but_keeps_identity():
    assert normalise_url("HTTPS://WWW.Example.org/Path/?utm_source=x&id=7#frag") == "https://example.org/Path?id=7"
    assert source_id("https://www.example.org/a/") == source_id("https://example.org/a")
    assert source_id("https://example.org/a") != source_id("https://example.org/b")
    assert source_id("https://example.org/a").startswith("s") and len(source_id("https://example.org/a")) == 12


def test_channel_mapping_and_fallback():
    assert channel_for("C", "LinkedIn posts") == ("post", "linkedin")
    assert channel_for("C", "Other LinkedIn pages") == ("post", "linkedin")
    assert channel_for("D", "Hugging Face datasets") == ("dataset", "huggingface")
    assert channel_for("D", "Something new") == ("reference", "something-new")


def test_repository_with_stars_language_and_description():
    src = parse_entry(entry("B", ["Most starred"], "pykeen/pykeen · 2,055 stars · Python — KG embeddings"))
    assert (src.kind, src.title, src.stars, src.language, src.description) == (
        "repository", "pykeen/pykeen", 2055, "Python", "KG embeddings")


def test_github_page_title_is_split_into_name_and_description():
    src = parse_entry(entry("B", ["GitHub pages surfaced by web search"], "GitHub - owner/tool: does things"))
    assert (src.title, src.description) == ("owner/tool", "does things")


def test_paper_fields_and_year_from_year_section():
    src = parse_entry(entry("A2", ["2019"], "A Re-evaluation of KG Completion Methods · ACL · 198 citations"))
    assert (src.kind, src.venue, src.citations, src.year) == ("paper", "ACL", 198, 2019)


def test_trailing_year_and_patent_year():
    paper = parse_entry(entry("A1", ["Newest papers from OpenAlex"], "Some paper (2026)"))
    assert (paper.title, paper.year, paper.channel) == ("Some paper", 2026, "openalex")
    patent = parse_entry(entry("D", ["Patents"], "Graph method · US2021123456A1 · Acme Corp"))
    assert (patent.kind, patent.patent_number, patent.year, patent.author) == ("patent", "US2021123456A1", 2021, "Acme Corp")


def test_merge_keeps_the_best_of_both_listings():
    a = parse_entry(entry("D", ["Hacker News"], "owner/repo · 10 points", "https://github.com/owner/repo"))
    b = parse_entry(entry("D", ["Hacker News", "Topic: rag"], "Show HN: repo · 50 points · a longer description"))
    merged = merge(a, b)
    assert merged.points == 50
    assert merged.title == "owner/repo"  # first listing's title wins unless truncated
    assert merged.search_topics == ["Topic: rag"]
    assert len(merged.listed_in) == 2

    truncated = parse_entry(entry("C", ["LinkedIn posts"], "A very long post title that was cut…"))
    full = parse_entry(entry("C", ["LinkedIn posts"], "A very long post title that was cut short here"))
    assert merge(truncated, full).title == "A very long post title that was cut short here"


def test_build_sources_deduplicates_by_url_and_skips_unlinked():
    entries = [
        entry("A1", ["2026"], "Paper", "https://doi.org/10.1/x"),
        entry("A1", ["Topical index", "Topic: rag"], "Paper", "https://www.doi.org/10.1/x/"),
        entry("A1", ["2026"], "No link", ""),
    ]
    sources = build_sources(entries)
    assert len(sources) == 1
    assert sources[0].search_topics == ["Topic: rag"]
