import json

import pytest

from gh_neofetch.card import MIN_WIDTH, ConfigError, build_card, load_config


def to_text(card):
    return ["".join(segment.text for segment in line) for line in card]


def one_field(key, value):
    return {"sections": [{"fields": [{"key": key, "value": value}]}]}


def test_layout():
    config = {
        "sections": [
            {"title": "me@github", "fields": [{"key": "Name", "value": "Me"}]},
            {"fields": [{"key": "Editor", "value": "Neovim"}]},
        ]
    }

    assert to_text(build_card(config)) == [
        "me@github -" + "—" * 49,
        ". Name: " + "." * 49 + " Me",
        ".",
        ". Editor: " + "." * 43 + " Neovim",
    ]


def test_field_styles():
    [line] = build_card(one_field("Name", "Me"))

    assert [segment.style for segment in line] == ["dots", "key", "dots", "value"]


def test_long_value_widens_every_row():
    config = one_field("Bio", "x" * 100)
    config["sections"][0]["title"] = "me"
    title, row = to_text(build_card(config))

    assert row == ". Bio: ... " + "x" * 100
    assert len(title) == len(row) > MIN_WIDTH


def two_columns(*values):
    fields = [{"key": "Key", "value": value} for value in values]
    return {"sections": [{"columns": 2, "fields": fields}]}


def test_two_columns():
    assert to_text(build_card(two_columns("1", "2", "3"))) == [
        ". Key: " + "." * 20 + " 1 | Key: " + "." * 21 + " 2",
        ". Key: " + "." * 51 + " 3",
    ]


@pytest.mark.parametrize("values", [("x" * 40, "1"), ("1", "x" * 40), ("x" * 41, "1")])
def test_long_value_widens_both_columns(values):
    config = two_columns(*values)
    config["sections"].append({"title": "Title"})
    row, _, title = to_text(build_card(config))

    assert all(value in row for value in values)
    assert row.count(" | ") == 1
    assert row.count("...") >= 2
    assert len(row) == len(title) > MIN_WIDTH


def test_placeholders_are_literal():
    [row] = to_text(build_card(one_field("Name", "{{name}}")))

    assert row.endswith(" {{name}}")


def test_load_config(tmp_path):
    path = tmp_path / "config.json"
    config = one_field("Name", "Zoë")
    path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    assert load_config(path) == config


def test_load_config_rejects_invalid_json(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{oops")

    with pytest.raises(ConfigError, match="not valid JSON"):
        load_config(path)


@pytest.mark.parametrize(
    ("config", "message"),
    [
        ([], "sections"),
        ({}, "sections"),
        ({"sections": ["text"]}, "section 1 must be an object"),
        ({"sections": [{"title": 1}]}, "title"),
        ({"sections": [{"columns": 3}]}, "columns"),
        ({"sections": [{"columns": "2"}]}, "columns"),
        ({"sections": [{"columns": 2.0}]}, "columns"),
        ({"sections": [{"fields": "text"}]}, "fields"),
        ({"sections": [{"fields": [{"key": "Name"}]}]}, "value"),
        ({"sections": [{"fields": [{"key": "Age", "value": 5}]}]}, "value"),
    ],
)
def test_bad_config_is_rejected(config, message):
    with pytest.raises(ConfigError, match=message):
        build_card(config)
