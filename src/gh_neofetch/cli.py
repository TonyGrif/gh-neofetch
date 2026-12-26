"""Command line interface."""

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from gh_neofetch.ascii_art import image_to_ascii
from gh_neofetch.card import ConfigError, build_card, load_config
from gh_neofetch.github import fetch_placeholders
from gh_neofetch.placeholders import fill_placeholders, find_placeholders
from gh_neofetch.render import DARK, LIGHT, render_svg, render_terminal


def main(argv: Sequence[str] | None = None) -> None:
    """Run the `gh-neofetch` command.

    Args:
        argv: Command line arguments, or None to use the ones the program was
            started with.

    Raises:
        SystemExit: If the arguments or input files are invalid. The exit code
            is non-zero.
    """
    args = parse_args(argv)
    try:
        run(args)
    except (OSError, ValueError) as error:
        sys.exit(f"gh-neofetch: error: {error}")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse the command line arguments.

    Args:
        argv: Arguments to parse, or None to use the ones the program was
            started with.

    Returns:
        The parsed arguments.
    """
    parser = argparse.ArgumentParser(
        prog="gh-neofetch",
        description="Show an image as ASCII art next to a card of your details.",
    )
    parser.add_argument("image", type=Path, help="image to turn into ASCII art")
    parser.add_argument("config", type=Path, help="JSON file with the card's text")
    parser.add_argument(
        "--username",
        metavar="NAME",
        help="GitHub user whose details fill placeholders such as {{name}}",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=38,
        help="width of the art in characters (default: %(default)s)",
    )
    parser.add_argument(
        "--invert", action="store_true", help="swap light and dark in the art"
    )
    parser.add_argument(
        "--svg",
        type=Path,
        metavar="DIR",
        help="also write neofetch-dark.svg and neofetch-light.svg to DIR",
    )
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> None:
    """Print the card, and write the SVG files if they were asked for.

    Args:
        args: Arguments from `parse_args`.

    Raises:
        ValueError: If the config or the art width is invalid, or if the config
            has placeholders but no username was given.
        OSError: If a file cannot be read or written, or a GitHub lookup fails.
    """
    config = load_config(args.config)
    if find_placeholders(config):
        if not args.username:
            raise ConfigError("the config has placeholders, so --username is needed")
        config = fill_placeholders(config, fetch_placeholders(args.username))

    card = build_card(config)
    art = image_to_ascii(args.image, args.width, args.invert)

    if args.svg:
        # Dark text on a light card needs the opposite shading.
        light_art = image_to_ascii(args.image, args.width, not args.invert)
        # Draw both before writing, so an error can't leave only one updated.
        images = {
            "neofetch-dark.svg": render_svg(art, card, DARK),
            "neofetch-light.svg": render_svg(light_art, card, LIGHT),
        }
        args.svg.mkdir(parents=True, exist_ok=True)
        for name, svg in images.items():
            (args.svg / name).write_text(svg, encoding="utf-8")

    use_color = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
    print(render_terminal(art, card, use_color))
