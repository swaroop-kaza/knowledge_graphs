"""The atlas and its Markdown copies show the same icons, from one table (src/knowledge_graphs/research/icons.py)."""

import json
import re
from pathlib import Path

import yaml

from knowledge_graphs.research import icons
from knowledge_graphs.research.markdown import KIND_LABEL

ROOT = Path(__file__).resolve().parents[2]
_EMOJI = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50]")


def test_the_atlas_reads_the_same_icon_table_the_markdown_pages_use():
    atlas = json.loads((ROOT / "atlas/data/atlas.json").read_text(encoding="utf-8"))
    assert atlas["icons"] == icons.for_atlas(), "run `make research` to refresh atlas/data/atlas.json"


def test_the_atlas_script_has_no_icon_of_its_own():
    """Every icon app.js draws comes from atlas.json, so the two cannot drift apart."""

    assert _EMOJI.findall((ROOT / "atlas/app.js").read_text(encoding="utf-8")) == []


def test_the_atlas_header_shows_each_view_with_its_icon():
    page = (ROOT / "atlas/index.html").read_text(encoding="utf-8")
    for view, icon in icons.VIEW.items():
        if view != "Home":
            assert f'<span class="ico" aria-hidden="true">{icon}</span>{view.replace("&", "&amp;")}</a>' in page, view


def test_every_layer_kind_and_status_has_an_icon_and_no_icon_means_two_things():
    taxonomy = yaml.safe_load((ROOT / "catalog/taxonomy.yaml").read_text(encoding="utf-8"))
    assert {layer["id"] for layer in taxonomy["layers"]} == set(icons.LAYER)
    assert set(KIND_LABEL) == set(icons.KIND)
    assert {"implemented", "partial", "planned"} <= set(icons.STATUS)
    for table in (icons.VIEW, icons.LAYER, icons.KIND):
        assert len(set(table.values())) == len(table), "an icon is used twice in one table"


def test_an_icon_goes_in_front_of_its_label():
    assert icons.kind_label("paper", "Paper") == "📄 Paper"
    assert icons.status_label("planned") == "⏳ planned"
    assert icons.status_label("unknown") == "unknown"
