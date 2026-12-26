"""Convert images to ASCII art."""

from pathlib import Path

from PIL import Image, ImageOps

# Ordered from sparse to dense.
CHARS = ' .`"^-+*o()[]{}?#%@M'

# Terminal characters are about twice as tall as they are wide.
CHAR_ASPECT = 0.5

# Pixels with less alpha than this (out of 255) are left blank.
MIN_ALPHA = 128


def image_to_ascii(
    path: str | Path, width: int = 38, invert: bool = False
) -> list[str]:
    """Convert an image to ASCII art.

    The height follows from the image's aspect ratio. Bright pixels become
    dense characters, which suits a dark background, and transparent pixels
    become spaces.

    Args:
        path: Path to an image in any format Pillow can read.
        width: Number of characters in each row.
        invert: Give dark pixels the dense characters instead, which suits a
            light background.

    Returns:
        The rows of the art from top to bottom, each `width` characters long.

    Raises:
        ValueError: If `width` is less than 1.
        OSError: If the file is missing or is not a readable image.
    """
    if width < 1:
        raise ValueError("width must be at least 1")

    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("LA")

    height = max(1, round(image.height / image.width * width * CHAR_ASPECT))
    image = image.resize((width, height))
    brightness = image.getchannel("L").tobytes()
    alpha = image.getchannel("A").tobytes()

    chars = CHARS[::-1] if invert else CHARS
    text = "".join(
        chars[level * (len(chars) - 1) // 255] if opacity >= MIN_ALPHA else " "
        for level, opacity in zip(brightness, alpha, strict=True)
    )
    return [text[i : i + width] for i in range(0, len(text), width)]
