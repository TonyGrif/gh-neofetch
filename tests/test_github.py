import io
from datetime import date
from email.message import Message
from urllib.error import HTTPError, URLError

import pytest

from gh_neofetch import github
from gh_neofetch.github import (
    GitHubError,
    account_age,
    fetch_placeholders,
    get_json,
    top_languages,
)

USER = {
    "login": "ada",
    "name": "Ada Example",
    "bio": "Compilers\r\nand cats",
    "company": "@example",
    "location": "London",
    "email": "ada@example.com",
    "blog": "https://example.com",
    "twitter_username": "ada_x",
    "created_at": "2020-03-15T23:00:00Z",
    "public_repos": 1234,
    "public_gists": 5,
    "followers": 6,
    "following": 7,
}


def make_repo(language="Python", fork=False, stars=0, forks=0):
    return {
        "language": language,
        "fork": fork,
        "stargazers_count": stars,
        "forks_count": forks,
    }


@pytest.fixture
def fake_api(monkeypatch):
    """Serve canned data in place of `get_json`, and record requested paths."""

    def install(user, repos):
        paths = []

        def fake_get_json(path):
            paths.append(path)
            if "/repos?" not in path:
                return user
            page = int(path.rpartition("=")[2])
            return repos[(page - 1) * 100 : page * 100]

        monkeypatch.setattr(github, "get_json", fake_get_json)
        return paths

    return install


@pytest.fixture
def fake_urlopen(monkeypatch):
    """Replace `urlopen` with one that returns or raises the given result."""

    def install(result):
        def urlopen(request, **_):
            if isinstance(result, Exception):
                raise result
            return io.BytesIO(result)

        monkeypatch.setattr(github, "urlopen", urlopen)

    return install


def http_error(code, headers=None):
    message = Message()
    for name, value in (headers or {}).items():
        message[name] = value
    return HTTPError("https://api.github.com", code, "Reason", message, None)


def test_every_placeholder(fake_api):
    fake_api(USER, [make_repo(stars=1000, forks=2), make_repo("Rust", stars=1)])

    assert fetch_placeholders("ada", today=date(2026, 5, 20)) == {
        "username": "ada",
        "name": "Ada Example",
        "bio": "Compilers and cats",
        "company": "example",
        "location": "London",
        "email": "ada@example.com",
        "blog": "https://example.com",
        "twitter": "ada_x",
        "created": "2020-03-15",
        "uptime": "6 years, 2 months",
        "repos": "1,234",
        "gists": "5",
        "followers": "6",
        "following": "7",
        "languages": "Python, Rust",
        "stars": "1,001",
        "forks": "2",
    }


def test_missing_details(fake_api):
    unset = ("name", "bio", "company", "location", "email", "blog", "twitter_username")
    fake_api(USER | dict.fromkeys(unset), [])
    values = fetch_placeholders("ada")

    assert values["name"] == "ada"
    for name in ("bio", "company", "location", "email", "blog", "twitter", "languages"):
        assert values[name] == ""


@pytest.mark.parametrize(("count", "pages"), [(99, 1), (100, 2), (250, 3)])
def test_all_repo_pages_are_loaded(fake_api, count, pages):
    paths = fake_api(USER, [make_repo(stars=1)] * count)

    assert fetch_placeholders("ada")["stars"] == str(count)
    assert len(paths) == 1 + pages


def test_username_is_escaped(fake_api):
    paths = fake_api(USER, [])
    fetch_placeholders("a/b?c")

    assert paths[0] == "/users/a%2Fb%3Fc"


def test_top_languages():
    names = ["Rust", "C", "Python", "Python", "Go", "Zig", None, None, None]
    repos = [make_repo(name) for name in names]
    repos += [make_repo("Java", fork=True)] * 5

    assert top_languages(repos) == "Python, C, Go, Rust"


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2020, 3, 15), "0 years, 0 months"),
        (date(2020, 4, 14), "0 years, 0 months"),
        (date(2020, 4, 15), "0 years, 1 month"),
        (date(2021, 3, 14), "0 years, 11 months"),
        (date(2021, 3, 15), "1 year, 0 months"),
        (date(2022, 1, 20), "1 year, 10 months"),
    ],
)
def test_account_age(today, expected):
    assert account_age(date(2020, 3, 15), today) == expected


def test_get_json(fake_urlopen):
    fake_urlopen(b'{"login": "ada"}')

    assert get_json("/users/ada") == {"login": "ada"}


@pytest.mark.parametrize(
    ("result", "message"),
    [
        (http_error(404), "user not found"),
        (http_error(429), "limit was reached$"),
        (
            http_error(
                403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1798315082"}
            ),
            r"limit was reached, try again after \d\d:\d\d$",
        ),
        (http_error(403), "403 Reason"),
        (http_error(500), "500 Reason"),
        (URLError("no connection"), "could not reach GitHub: no connection"),
        (TimeoutError("timed out"), "could not read GitHub's response: timed out"),
        (b"<html>", "could not read GitHub's response"),
    ],
)
def test_failed_requests(fake_urlopen, result, message):
    fake_urlopen(result)

    with pytest.raises(GitHubError, match=message):
        get_json("/users/ada")
