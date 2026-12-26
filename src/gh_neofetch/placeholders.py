"""Fill in placeholders such as {{name}} in a card config."""

import re
from typing import Any

from gh_neofetch.card import ConfigError

PLACEHOLDER = re.compile(r"\{\{\s*(.*?)\s*\}\}")


def find_placeholders(config: dict[str, Any]) -> set[str]:
    """Find the placeholders used in a config's titles and values.

    Args:
        config: A valid config, such as one from `load_config`.

    Returns:
        The placeholder names without their braces.
    """
    names: set[str] = set()
    for section in config["sections"]:
        names.update(PLACEHOLDER.findall(section.get("title", "")))
        for field in section.get("fields", []):
            names.update(PLACEHOLDER.findall(field["value"]))
    return names


def fill_placeholders(config: dict[str, Any], values: dict[str, str]) -> dict[str, Any]:
    """Replace the placeholders in a config's titles and values.

    Args:
        config: A valid config, such as one from `load_config`. It is not
            changed.
        values: The text for each placeholder, by name.

    Returns:
        A copy of the config with the placeholders filled in.

    Raises:
        ConfigError: If the config uses a placeholder that is not in `values`.
    """
    if unknown := find_placeholders(config) - values.keys():
        raise ConfigError(f"unknown placeholders: {', '.join(sorted(unknown))}")

    def fill(text: str) -> str:
        return PLACEHOLDER.sub(lambda match: values[match[1]], text)

    sections = [
        section
        | {
            "title": fill(section.get("title", "")),
            "fields": [
                field | {"value": fill(field["value"])}
                for field in section.get("fields", [])
            ],
        }
        for section in config["sections"]
    ]
    return config | {"sections": sections}
