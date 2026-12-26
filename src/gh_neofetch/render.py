"""Draw ASCII art and a card side by side, as terminal text or SVG."""

from itertools import zip_longest
from typing import NamedTuple
from xml.sax.saxutils import escape

from gh_neofetch.card import Line, Segment, Style

ANSI_CODES: dict[Style, str] = {
    "title": "1",  # bold
    "key": "33",  # yellow
    "value": "36",  # cyan
    "dots": "90",  # gray
}

# SVG measurements in pixels. Monospace characters are about 0.6em wide.
FONT_SIZE = 16
CHAR_WIDTH = 9.6
LINE_HEIGHT = 20
PADDING = 15


class Theme(NamedTuple):
    """The colors of an SVG card, as hex codes.

    Attributes:
        background: Fill of the card itself.
        art: Color of the ASCII art.
        text: Color of each style of card text.
    """

    background: str
    art: str
    text: dict[Style, str]


# Colors from https://github.com/jeantimex/neofetch-profile
DARK = Theme(
    background="#161b22",
    art="#c9d1d9",
    text={
        "title": "#c9d1d9",
        "key": "#ffa657",
        "value": "#a5d6ff",
        "dots": "#616e7f",
    },
)
LIGHT = Theme(
    background="#f6f8fa",
    art="#24292f",
    text={
        "title": "#24292f",
        "key": "#953800",
        "value": "#0a3069",
        "dots": "#c2cfde",
    },
)


def render_terminal(art: list[str], card: list[Line], color: bool = True) -> str:
    """Draw the art and card as text for a terminal.

    Args:
        art: Rows of ASCII art, all the same length.
        card: Lines of the card from `build_card`.
        color: Whether to add ANSI color codes to the card.

    Returns:
        The art on the left and the card on the right, joined by newlines. The
        shorter of the two is padded with blank space at the bottom.
    """
    art_width = len(art[0]) if art else 0
    rows = []
    for art_row, line in zip_longest(art, card):
        left = (art_row or "").ljust(art_width)
        right = "".join(
            f"\033[{ANSI_CODES[segment.style]}m{segment.text}\033[0m"
            if color
            else segment.text
            for segment in line or []
        )
        rows.append(f"{left}  {right}".rstrip())
    return "\n".join(rows)


def render_svg(art: list[str], card: list[Line], theme: Theme) -> str:
    """Draw the art and card as an SVG image.

    The same arguments always give exactly the same output.

    Args:
        art: Rows of ASCII art, all the same length.
        card: Lines of the card from `build_card`.
        theme: Colors to use, such as `DARK` or `LIGHT`.

    Returns:
        A complete SVG document, sized to fit its content.
    """
    art_width = len(art[0]) if art else 0
    card_width = max((sum(len(s.text) for s in line) for line in card), default=0)
    card_x = round(PADDING + (art_width + 1) * CHAR_WIDTH)
    width = round(card_x + card_width * CHAR_WIDTH + PADDING)
    height = max(len(art), len(card)) * LINE_HEIGHT + 2 * PADDING

    art_rows = "\n".join(svg_row(escape(row), PADDING, i) for i, row in enumerate(art))
    card_rows = "\n".join(
        svg_row("".join(svg_segment(segment, theme) for segment in line), card_x, i)
        for i, line in enumerate(card)
    )
    return f"""\
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"
     font-family="Consolas, Monaco, monospace" font-size="{FONT_SIZE}">
<style>text {{ white-space: pre; }}</style>
<rect width="{width}" height="{height}" rx="15" fill="{theme.background}"/>
<g fill="{theme.art}">
{art_rows}
</g>
<g>
{card_rows}
</g>
</svg>
"""


def svg_row(content: str, x: int, row: int) -> str:
    """Place one row of text in an SVG image.

    Args:
        content: Escaped text or SVG markup to put in the row.
        x: Distance from the left edge in pixels.
        row: Index of the row, starting from 0 at the top.

    Returns:
        A `<text>` element.
    """
    y = PADDING + FONT_SIZE + row * LINE_HEIGHT
    return f'<text x="{x}" y="{y}">{content}</text>'


def svg_segment(segment: Segment, theme: Theme) -> str:
    """Draw one segment of a card line in its theme color.

    Args:
        segment: The text to draw.
        theme: Colors to use.

    Returns:
        A `<tspan>` element with its text escaped.
    """
    color = theme.text[segment.style]
    return f'<tspan fill="{color}">{escape(segment.text)}</tspan>'
