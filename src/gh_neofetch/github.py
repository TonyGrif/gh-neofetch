"""Look up a user's public details with the GitHub API."""

import json
import ssl
from collections import Counter
from datetime import UTC, date, datetime
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import certifi

API_URL = "https://api.github.com"
TIMEOUT_SECONDS = 10
REPOS_PER_PAGE = 100
MAX_LANGUAGES = 4


class GitHubError(OSError):
    """A GitHub lookup failed."""


def fetch_placeholders(username: str, today: date | None = None) -> dict[str, str]:
    """Look up the value of every placeholder for a GitHub user.

    Args:
        username: The GitHub username to look up.
        today: The date to measure the account's age on, or None for the
            current date.

    Returns:
        The text for each placeholder, by name. Details that the user has not
        set on GitHub are empty.

    Raises:
        GitHubError: If the user does not exist or a request fails.
    """
    user_path = f"/users/{quote(username, safe='')}"
    user = get_json(user_path)
    repos = fetch_repos(user_path)
    created = date.fromisoformat(user["created_at"][:10])

    values = {
        "username": user["login"],
        "name": user["name"] or user["login"],
        "bio": user["bio"],
        "company": (user["company"] or "").removeprefix("@"),
        "location": user["location"],
        "email": user["email"],
        "blog": user["blog"],
        "twitter": user["twitter_username"],
        "created": created.isoformat(),
        "uptime": account_age(created, today or datetime.now(UTC).date()),
        "repos": f"{user['public_repos']:,}",
        "gists": f"{user['public_gists']:,}",
        "followers": f"{user['followers']:,}",
        "following": f"{user['following']:,}",
        "languages": top_languages(repos),
        "stars": f"{sum(repo['stargazers_count'] for repo in repos):,}",
        "forks": f"{sum(repo['forks_count'] for repo in repos):,}",
    }
    # Each value has to fit on one line, but a bio can contain line breaks.
    return {name: " ".join((value or "").split()) for name, value in values.items()}


def fetch_repos(user_path: str) -> list[dict[str, Any]]:
    """Get all of a user's public repositories.

    Args:
        user_path: The user's API path, such as "/users/octocat".

    Returns:
        The repositories as described by the GitHub API.

    Raises:
        GitHubError: If a request fails.
    """
    repos = []
    page = 1
    while True:
        batch = get_json(f"{user_path}/repos?per_page={REPOS_PER_PAGE}&page={page}")
        repos += batch
        if len(batch) < REPOS_PER_PAGE:
            return repos
        page += 1


def top_languages(repos: list[dict[str, Any]]) -> str:
    """List the most common main languages, leaving out forked repositories.

    Args:
        repos: Repositories as described by the GitHub API.

    Returns:
        Up to `MAX_LANGUAGES` names separated by commas, most common first.
        Languages used equally often are in alphabetical order.
    """
    counts = Counter(
        repo["language"] for repo in repos if repo["language"] and not repo["fork"]
    )
    ranked = sorted(counts, key=lambda language: (-counts[language], language))
    return ", ".join(ranked[:MAX_LANGUAGES])


def account_age(created: date, today: date) -> str:
    """Describe the time since an account was created.

    Days are left out so that the text only changes once a month.

    Args:
        created: The date the account was created.
        today: The date to measure the age on.

    Returns:
        The completed years and months, such as "5 years, 1 month".
    """
    total_months = (today.year - created.year) * 12 + today.month - created.month
    if today.day < created.day:
        total_months -= 1
    years, months = divmod(total_months, 12)
    return (
        f"{years} year{'' if years == 1 else 's'}, "
        f"{months} month{'' if months == 1 else 's'}"
    )


def get_json(path: str) -> Any:
    """Send a GET request to the GitHub API, without signing in.

    Args:
        path: The API path, such as "/users/octocat".

    Returns:
        The parsed JSON response.

    Raises:
        GitHubError: If the request fails or the response is not valid JSON.
    """
    request = Request(
        API_URL + path,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "gh-neofetch",
        },
    )
    # Some Python builds can't find the system's certificates, so use certifi's.
    context = ssl.create_default_context(cafile=certifi.where())
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS, context=context) as response:
            return json.load(response)
    except HTTPError as error:
        raise GitHubError(describe_http_error(error)) from error
    except URLError as error:
        raise GitHubError(f"could not reach GitHub: {error.reason}") from error
    except (OSError, HTTPException, ValueError) as error:
        raise GitHubError(f"could not read GitHub's response: {error}") from error


def describe_http_error(error: HTTPError) -> str:
    """Explain an error response from the GitHub API.

    Args:
        error: The error response.

    Returns:
        A one-line message for the user.
    """
    if error.code == 404:
        return "GitHub user not found"
    if error.code == 429 or error.headers.get("X-RateLimit-Remaining") == "0":
        message = "GitHub's hourly request limit was reached"
        if reset := error.headers.get("X-RateLimit-Reset"):
            time = datetime.fromtimestamp(int(reset), UTC).astimezone()
            message += f", try again after {time:%H:%M}"
        return message
    return f"GitHub returned an error: {error.code} {error.reason}"
