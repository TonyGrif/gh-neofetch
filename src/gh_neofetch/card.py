"""Load a card config and lay it out as lines of styled text."""

import json
from itertools import batched
from pathlib import Path
from typing import Any, Literal, NamedTuple

MIN_WIDTH = 60
MIN_DOTS = 3
ROW_START = ". "
COLUMN_GAP = " | "

type Style = Literal["title", "key", "value", "dots"]


class ConfigError(ValueError):
    """The config is not valid JSON or has the wrong structure."""


class Segment(NamedTuple):
    """A piece of text drawn in a single style.

    Attributes:
        text: The characters to draw.
        style: The role of the text, which decides its color.
    """

    text: str
    style: Style


type Line = list[Segment]


def load_config(path: str | Path) -> dict[str, Any]:
    """Read a card config from a JSON file and check its structure.

    Args:
        path: Path to a UTF-8 encoded JSON file.

    Returns:
        The parsed config, ready to pass to `build_card`.

    Raises:
        ConfigError: If the file is not valid JSON or has the wrong structure.
        OSError: If the file cannot be read.
    """
    try:
        config = json.loads(Path(path).read_text(encoding="utf-8"))
    except ValueError as error:
        raise ConfigError(f"{path} is not valid JSON: {error}") from error
    validate_config(config)
    return config


def validate_config(config: Any) -> None:
    """Check that a config has the structure `build_card` expects.

    A config needs a "sections" list. Each section can have a "title" and a
    list of "fields", and each field needs a "key" and a "value". Titles, keys
    and values must be text. "columns" can be 1 or 2, and is 1 if left out.
    Unknown options are ignored.

    Args:
        config: The parsed config to check.

    Raises:
        ConfigError: If anything is missing or has the wrong type. The message
            names the section at fault.
    """
    if not isinstance(config, dict) or not isinstance(config.get("sections"), list):
        raise ConfigError('config must be an object with a "sections" list')

    for number, section in enumerate(config["sections"], start=1):
        if not isinstance(section, dict):
            raise ConfigError(f"section {number} must be an object")
        if not isinstance(section.get("title", ""), str):
            raise ConfigError(f'section {number}: "title" must be text')
        columns = section.get("columns", 1)
        if not isinstance(columns, int) or columns not in (1, 2):
            raise ConfigError(f'section {number}: "columns" must be 1 or 2')
        fields = section.get("fields", [])
        if not isinstance(fields, list):
            raise ConfigError(f'section {number}: "fields" must be a list')
        for field in fields:
            if not isinstance(field, dict) or not all(
                isinstance(field.get(name), str) for name in ("key", "value")
            ):
                raise ConfigError(
                    f'section {number}: each field needs a text "key" and "value"'
                )


def build_card(config: dict[str, Any]) -> list[Line]:
    """Lay out a config as lines of styled text.

    Each section becomes an optional title line followed by its fields, with a
    line holding a single dot between sections. Fields get a row each, or share
    rows in pairs if the section has two columns. Title lines and field rows
    all have the same width.

    Args:
        config: A config with the structure described in `validate_config`.

    Returns:
        The lines of the card from top to bottom.

    Raises:
        ConfigError: If the config has the wrong structure.
    """
    validate_config(config)
    sections = config["sections"]
    width = card_width(sections)

    lines: list[Line] = []
    for section in sections:
        if lines:
            lines.append([Segment(".", "dots")])
        if title := section.get("title"):
            lines.append([Segment(f"{title} -".ljust(width, "—"), "title")])
        for fields in field_rows(section):
            lines.append(row_line(fields, width))
    return lines


def field_rows(section: dict[str, Any]) -> list[tuple[dict[str, str], ...]]:
    """Group a section's fields into the rows they are shown on.

    Args:
        section: A section of a valid config.

    Returns:
        The fields of each row. With two columns and an odd number of fields,
        the last field has a row to itself.
    """
    fields = section.get("fields", [])
    return list(batched(fields, section.get("columns", 1), strict=False))


def card_width(sections: list[dict[str, Any]]) -> int:
    """Find the width needed to fit every title and field without truncation.

    Args:
        sections: The "sections" list of a valid config.

    Returns:
        The width in characters, never less than `MIN_WIDTH`.
    """
    widths = [MIN_WIDTH]
    for section in sections:
        widths.append(len(section.get("title", "")) + len(" -"))
        for fields in field_rows(section):
            # A field looks like "Key: ... Value".
            longest = max(len(f"{f['key']}:  {f['value']}") for f in fields) + MIN_DOTS
            column = len(ROW_START) + longest
            widths.append(column * len(fields) + len(COLUMN_GAP) * (len(fields) - 1))
    return max(widths)


def row_line(fields: tuple[dict[str, str], ...], width: int) -> Line:
    """Lay out a row holding one field, or two separated by a line.

    Args:
        fields: The one or two fields to show.
        width: Total length of the row in characters.

    Returns:
        The row as styled segments.
    """
    start = Segment(ROW_START, "dots")
    if len(fields) == 1:
        return [start, *field_segments(fields[0], width - len(ROW_START))]

    left, right = fields
    right_width = (width - len(COLUMN_GAP)) // 2
    left_width = width - len(ROW_START) - len(COLUMN_GAP) - right_width
    return [
        start,
        *field_segments(left, left_width),
        Segment(COLUMN_GAP, "dots"),
        *field_segments(right, right_width),
    ]


def field_segments(field: dict[str, str], width: int) -> Line:
    """Lay out one field as "Key: ..... Value".

    Args:
        field: The field to show.
        width: Total length of the text in characters.

    Returns:
        The styled segments, with dots filling the space between the key and
        the value.
    """
    key, value = field["key"], field["value"]
    dots = "." * (width - len(f"{key}:  {value}"))
    return [
        Segment(f"{key}:", "key"),
        Segment(f" {dots} ", "dots"),
        Segment(value, "value"),
    ]
