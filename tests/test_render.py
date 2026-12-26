from xml.etree import ElementTree

import pytest

from gh_neofetch.card import Segment, build_card
from gh_neofetch.render import DARK, LIGHT, render_svg, render_terminal

SVG = "{http://www.w3.org/2000/svg}"
CARD = [[Segment("Name:", "key"), Segment(" Me", "value")]]


def test_terminal_plain():
    assert render_terminal(["@@"], CARD, color=False) == "@@  Name: Me"


def test_terminal_color():
    expected = "@@  \033[33mName:\033[0m\033[36m Me\033[0m"

    assert render_terminal(["@@"], CARD) == expected


def test_terminal_art_taller_than_card():
    assert render_terminal(["@@", "##"], CARD, color=False) == "@@  Name: Me\n##"


def test_terminal_card_taller_than_art():
    expected = "@@  Name: Me\n    Name: Me"

    assert render_terminal(["@@"], CARD * 2, color=False) == expected


def test_svg_keeps_special_characters():
    value = "<b> & \"quotes\" 'too'"
    card = build_card({"sections": [{"fields": [{"key": "A&B", "value": value}]}]})
    root = ElementTree.fromstring(render_svg(["<&>"], card, DARK))
    art_row, card_row = root.iter(f"{SVG}text")

    assert art_row.text == "<&>"
    assert "".join(card_row.itertext()).startswith(". A&B: ...")
    assert "".join(card_row.itertext()).endswith(value)


@pytest.mark.parametrize("theme", [DARK, LIGHT])
def test_svg_uses_theme_colors(theme):
    root = ElementTree.fromstring(render_svg(["@@"], CARD, theme))
    rect = root.find(f"{SVG}rect")
    fills = [tspan.get("fill") for tspan in root.iter(f"{SVG}tspan")]

    assert rect is not None
    assert rect.get("fill") == theme.background
    assert fills == [theme.text["key"], theme.text["value"]]


def test_svg_grows_with_content():
    small = ElementTree.fromstring(render_svg(["@"], CARD, DARK))
    large = ElementTree.fromstring(render_svg(["@" * 9] * 9, CARD, DARK))

    for side in ("width", "height"):
        assert int(large.get(side, 0)) > int(small.get(side, 0))


def test_svg_keeps_leading_spaces():
    root = ElementTree.fromstring(render_svg(["  @"], CARD, DARK))
    art_row = next(root.iter(f"{SVG}text"))

    assert art_row.text == "  @"
    # Browsers collapse the spaces without this rule.
    assert "white-space: pre" in root.findtext(f"{SVG}style", "")
