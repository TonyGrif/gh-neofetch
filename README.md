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
| `--username NAME` | GitHub user whose details fill the [placeholders](#placeholders) |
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
- Add `"columns": 2` to a section to show its fields in pairs. This suits short
  values such as numbers.
- Titles, keys and values must be text, so write `"5"` rather than `5`.
- The card widens to fit long values.
- Only what is in the file is shown. Nothing is added by default.

Config files for neofetch-profile also load, but only `sections`, `title`,
`fields`, `key` and `value` are used from them. Other options are ignored.

### Placeholders

Titles and values can include details from a GitHub profile:

```json
{ "key": "Languages", "value": "{{languages}}" }
```

Use `--username` to say whose details to look up:

```sh
uv run gh-neofetch photo.png neofetch.json --username octocat
```

| Placeholder | Description |
|-------------|-------------|
| `{{username}}` | GitHub username |
| `{{name}}` | Display name, or the username if there is none |
| `{{bio}}` | Bio |
| `{{company}}` | Company |
| `{{location}}` | Location |
| `{{email}}` | Public email address |
| `{{blog}}` | Website |
| `{{twitter}}` | Twitter/X username |
| `{{created}}` | Date the account was created, such as `2020-03-15` |
| `{{uptime}}` | Age of the account, such as `6 years, 2 months` |
| `{{languages}}` | The four most common main languages, not counting forked repositories |
| `{{repos}}` | Number of public repositories |
| `{{gists}}` | Number of public gists |
| `{{stars}}` | Stars across all public repositories |
| `{{forks}}` | Forks across all public repositories |
| `{{followers}}` | Number of followers |
| `{{following}}` | Number of accounts followed |

- Details that aren't set on GitHub are left blank.
- Any other placeholder, such as `{{commits}}`, is an error.
- Only public data is used, so no token is needed. GitHub allows 60 of these
  requests an hour from one IP address. Each run makes two, plus one for every
  100 repositories.
- Without placeholders, nothing is requested from GitHub.

For example, this section shows your GitHub stats:

```json
{
  "title": "GitHub Stats",
  "columns": 2,
  "fields": [
    { "key": "Repos", "value": "{{repos}}" },
    { "key": "Stars", "value": "{{stars}}" },
    { "key": "Forks", "value": "{{forks}}" },
    { "key": "Followers", "value": "{{followers}}" },
    { "key": "Uptime", "value": "{{uptime}}" }
  ]
}
```

```
GitHub Stats -——————————————————————————————————————————————
. Repos: ................. 54 | Stars: ................... 3
. Forks: .................. 2 | Followers: .............. 10
. Uptime: ................................ 4 years, 8 months
```

## GitHub Profile

1. Create the SVGs in your profile repository, which is the one named after
   your username:

   ```sh
   uv run gh-neofetch photo.png neofetch.json --username NAME --svg path/to/profile-repo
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

Run the command again to update the SVGs. They only change if the image, the
configuration or the details on GitHub have changed.

### Update automatically

[`examples/update-card.yml`](examples/update-card.yml) is a GitHub Actions
workflow that redraws the card on the 1st of each month. It needs no token or
other setup:

1. Add your `neofetch.json` to your profile repository.
2. Copy `update-card.yml` to `.github/workflows/update-card.yml` in the same
   repository.
3. On the repository's **Actions** tab, choose **Update profile card** and press
   **Run workflow** to create the first card.
4. Add the `<picture>` snippet above to the repository's `README.md`.

The card uses your GitHub avatar. To use another image, add it to the repository
and set `IMAGE` at the top of the workflow to its path.

- **Inactive repositories:** GitHub turns off schedules in public repositories
  after 60 days without activity. Including `{{uptime}}` in the card avoids
  this, because it changes every month and so leads to a commit.
- **Request limit:** the machines that run workflows are shared, so others may
  have used up GitHub's hourly limit. The workflow then tries again for about an
  hour. If it still fails, the old card stays until the next run.

## Development

```sh
uv run pytest
uv run ruff check .
uv run ruff format .
uv run ty check
```

## License

[MIT](LICENSE)
