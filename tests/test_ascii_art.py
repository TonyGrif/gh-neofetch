import pytest
from PIL import Image

from gh_neofetch.ascii_art import CHARS, image_to_ascii


@pytest.fixture
def black_to_white(tmp_path):
    """An image that is black on the left half and white on the right."""
    path = tmp_path / "image.png"
    image = Image.new("L", (40, 40), 0)
    image.paste(255, (20, 0, 40, 40))
    image.save(path)
    return path


def test_size_accounts_for_character_shape(black_to_white):
    art = image_to_ascii(black_to_white, width=20)

    assert len(art) == 10
    assert all(len(row) == 20 for row in art)


def test_bright_pixels_are_dense(black_to_white):
    row = image_to_ascii(black_to_white, width=20)[0]

    assert row[0] == CHARS[0]
    assert row[-1] == CHARS[-1]


def test_invert_swaps_light_and_dark(black_to_white):
    row = image_to_ascii(black_to_white, width=20, invert=True)[0]

    assert row[0] == CHARS[-1]
    assert row[-1] == CHARS[0]


@pytest.mark.parametrize("invert", [False, True])
def test_transparent_pixels_are_blank(tmp_path, invert):
    path = tmp_path / "clear.png"
    Image.new("RGBA", (10, 10), (255, 255, 255, 0)).save(path)

    assert set("".join(image_to_ascii(path, invert=invert))) == {" "}


def test_very_wide_image_keeps_one_row(tmp_path):
    path = tmp_path / "wide.png"
    Image.new("L", (500, 1), 255).save(path)

    assert image_to_ascii(path, width=10) == ["M" * 10]


def test_width_must_be_positive(black_to_white):
    with pytest.raises(ValueError, match="width"):
        image_to_ascii(black_to_white, width=0)
