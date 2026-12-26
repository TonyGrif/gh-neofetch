# gh-neofetch

Show an image as ASCII art next to a card of your details, in the terminal or
as an SVG for your GitHub profile. Inspired by
[neofetch-profile](https://github.com/jeantimex/neofetch-profile), but it runs
locally.

```
%%%%%%%%  ada@github -————————————————————————————————————————————————
%%%%%%%%  . Name: ........................................ Ada Example
%%%%%%%%  . Job Title: ............................. Software Engineer
          . Languages: ...................... Python, Rust, TypeScript
          .
          . Hobbies.Software: ................... Compilers, Pixel Art
          . Hobbies.Hardware: ................... Mechanical Keyboards
          .
          Contact -———————————————————————————————————————————————————
          . Email: ................................... ada@example.com
          . Website: ............................. https://example.com
```

## Usage

You need [uv](https://docs.astral.sh/uv/), which also takes care of Python
3.15. From a clone of this repository:

```sh
uv run gh-neofetch photo.png examples/neofetch.json
```

| Option | Description |
|--------|-------------|
| `--width N` | Width of the art in characters (default: 38) |
| `--invert` | Swap light and dark in the art |
| `--svg DIR` | Also write `neofetch-dark.svg` and `neofetch-light.svg` to `DIR` |

Colors are turned off when the output is piped or `NO_COLOR` is set.

The image can be any format [Pillow](https://pillow.readthedocs.io/) reads,
such as PNG, JPEG or WebP. Transparent areas are left blank.

## Configuration

The configuration is a JSON file with a list of sections. See
[`examples/neofetch.json`](examples/neofetch.json) for a complete one.

```json
{
  "sections": [
    {
      "title": "ada@github",
      "fields": [
        { "key": "Name", "value": "Ada Example" }
      ]
    }
  ]
}
```

- `title` is optional.
- Titles, keys and values must be text, so write `"5"` rather than `5`.
- The card widens to fit long values.

Config files for neofetch-profile also load, but only `sections`, `title`,
`fields`, `key` and `value` are used. Other options are ignored, and
placeholders such as `{{name}}` are printed as they are.

## GitHub Profile

1. Create the SVGs in your profile repository, which is the one named after
   your username:

   ```sh
   uv run gh-neofetch photo.png neofetch.json --svg path/to/profile-repo
   ```

2. Show the card on your profile by adding this to the `README.md` in that
   repository. Visitors using GitHub in dark mode see `neofetch-dark.svg`, and
   everyone else sees `neofetch-light.svg`:

   ```html
   <picture>
     <source media="(prefers-color-scheme: dark)" srcset="neofetch-dark.svg">
     <img alt="Neofetch-style profile card" src="neofetch-light.svg">
   </picture>
   ```

   To show the same card to everyone, use
   `![Neofetch-style profile card](neofetch-dark.svg)` instead.

3. Commit the README and both SVGs.

Running the command again with the same input creates identical files.

## Development

```sh
uv run pytest
uv run ruff check .
uv run ruff format .
uv run ty check
```

## Roadmap

- **GitHub API:** fill in `{{username}}`, `{{name}}`, `{{languages}}` and
  similar placeholders from the GitHub API.
- **GitHub Actions:** recreate the SVGs on a schedule and commit them to the
  profile repository when they change.
