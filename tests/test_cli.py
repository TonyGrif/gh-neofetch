import json

import pytest
from PIL import Image

from gh_neofetch.cli import main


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
