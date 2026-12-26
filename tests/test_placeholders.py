from copy import deepcopy

import pytest

from gh_neofetch.card import ConfigError
from gh_neofetch.placeholders import fill_placeholders, find_placeholders

CONFIG = {
    "sections": [
        {
            "title": "{{username}}@github",
            "fields": [
                {"key": "Name", "value": "{{name}}"},
                {"key": "Repos", "value": "{{repos}} repos, {{ stars }} stars"},
            ],
        },
        {"fields": [{"key": "Editor", "value": "Neovim"}]},
        {"title": "Contact"},
    ]
}
VALUES = {"username": "ada", "name": "Ada", "repos": "5", "stars": "9", "bio": ""}


def test_find_placeholders():
    assert find_placeholders(CONFIG) == {"username", "name", "repos", "stars"}


def test_fill_placeholders():
    original = deepcopy(CONFIG)
    first, second, third = fill_placeholders(CONFIG, VALUES)["sections"]

    assert first["title"] == "ada@github"
    assert [field["value"] for field in first["fields"]] == ["Ada", "5 repos, 9 stars"]
    assert second["fields"] == [{"key": "Editor", "value": "Neovim"}]
    assert third["title"] == "Contact"
    assert original == CONFIG


def test_filled_text_is_not_filled_again():
    values = VALUES | {"name": r"{{username}} \1"}
    section = fill_placeholders(CONFIG, values)["sections"][0]

    assert section["fields"][0]["value"] == r"{{username}} \1"


def test_unknown_placeholders_are_rejected():
    config = {"sections": [{"title": "{{commits}} {{user-name}} {{name}}"}]}

    with pytest.raises(ConfigError, match="unknown placeholders: commits, user-name"):
        fill_placeholders(config, VALUES)
