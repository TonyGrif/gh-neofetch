import json

import pytest
from PIL import Image

from gh_neofetch import cli
from gh_neofetch.cli import main
from gh_neofetch.github import GitHubError


@pytest.fixture
def image(tmp_path):
    path = tmp_path / "image.png"
    Image.new("L", (10, 10), 255).save(path)
    return str(path)


@pytest.fixture
def config(tmp_path):
    path = tmp_path / "config.json"
    fields = [{"key": "Name", "value": "Me"}]
    path.write_text(json.dumps({"sections": [{"fields": fields}]}))
    return str(path)


@pytest.fixture
def placeholder_config(tmp_path):
    path = tmp_path / "placeholders.json"
    path.write_text(json.dumps({"sections": [{"title": "{{username}}@github"}]}))
    return str(path)


@pytest.fixture(autouse=True)
def lookups(monkeypatch):
    """Replace the GitHub lookup, and record the usernames requested."""
    usernames = []

    def fake_fetch(username):
        usernames.append(username)
        if username == "missing":
            raise GitHubError("GitHub user not found")
        return {"username": username}

    monkeypatch.setattr(cli, "fetch_placeholders", fake_fetch)
    return usernames


def test_prints_plain_card_when_piped(image, config, capsys):
    main([image, config, "--width", "4"])

    output = capsys.readouterr().out
    assert output.startswith("MMMM  . Name: ...")
    assert "\033" not in output


@pytest.mark.parametrize(("no_color", "colored"), [("", True), ("1", False)])
def test_color_in_terminal(image, config, capsys, monkeypatch, no_color, colored):
    monkeypatch.setattr("sys.stdout.isatty", lambda: True)
    monkeypatch.setenv("NO_COLOR", no_color)
    main([image, config])

    assert ("\033" in capsys.readouterr().out) == colored


def test_writes_svgs_with_opposite_shading(image, config, tmp_path):
    folder = tmp_path / "new" / "folder"
    main([image, config, "--width", "4", "--svg", str(folder)])

    assert ">MMMM<" in (folder / "neofetch-dark.svg").read_text()
    assert ">    <" in (folder / "neofetch-light.svg").read_text()


def test_svgs_are_repeatable(image, config, tmp_path):
    names = ("neofetch-dark.svg", "neofetch-light.svg")
    runs = []
    for _ in range(2):
        main([image, config, "--svg", str(tmp_path)])
        runs.append([(tmp_path / name).read_bytes() for name in names])

    assert runs[0] == runs[1]


@pytest.mark.parametrize("bad_input", ["image", "config"])
@pytest.mark.parametrize("exists", [True, False])
def test_bad_input_exits_without_writing(
    image, config, tmp_path, capsys, bad_input, exists
):
    bad = tmp_path / "bad"
    if exists:
        bad.write_text("not an image or JSON")
    paths = {"image": image, "config": config, bad_input: str(bad)}
    folder = tmp_path / "svg"

    with pytest.raises(SystemExit) as error:
        main([paths["image"], paths["config"], "--svg", str(folder)])

    assert str(error.value).startswith("gh-neofetch: error: ")
    assert not folder.exists()
    assert capsys.readouterr().out == ""


def test_fills_placeholders(image, placeholder_config, capsys):
    main([image, placeholder_config, "--username", "ada"])

    assert "ada@github -" in capsys.readouterr().out


def test_no_lookup_without_placeholders(image, config, lookups):
    main([image, config, "--username", "ada"])

    assert lookups == []


@pytest.mark.parametrize(
    ("options", "message"),
    [([], "--username is needed"), (["--username", "missing"], "user not found")],
)
def test_failed_lookup_keeps_existing_svgs(
    image, placeholder_config, tmp_path, options, message
):
    svg = tmp_path / "neofetch-dark.svg"
    svg.write_text("old card")

    with pytest.raises(SystemExit, match=message):
        main([image, placeholder_config, "--svg", str(tmp_path), *options])

    assert svg.read_text() == "old card"
    assert not (tmp_path / "neofetch-light.svg").exists()
