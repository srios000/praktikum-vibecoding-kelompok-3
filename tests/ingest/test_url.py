"""URL input, SPEC.md F1 and F7. No network: a fake download() replays the saved HTML."""

import json

from tests.conftest import FIX


def load_manifest():
    return json.loads((FIX / "failure_manifest.json").read_text(encoding="utf-8"))


def fake_download_from_manifest(calls=None):
    """Build a download(url, timeout) that answers from failure_manifest.json."""
    by_url = {e["input_ref"]: e["mock"] for e in load_manifest()["url_batch"]}

    def download(url, timeout=10):
        if calls is not None:
            calls.append((url, timeout))
        mock = by_url[url]
        if mock.get("timeout"):
            raise TimeoutError(url)
        html = ""
        if mock["html_file"]:
            html = (FIX / mock["html_file"]).read_text(encoding="utf-8")
        return mock["status"], html

    return download


def test_each_bad_url_gets_its_readable_reason(fetch_urls):
    batch = load_manifest()["url_batch"]
    urls = [e["input_ref"] for e in batch]
    articles, failures = fetch_urls(urls, download=fake_download_from_manifest())

    expected = {
        e["input_ref"]: e["expected"]["reason"]
        for e in batch
        if e["expected"]["outcome"] == "failure"
    }
    assert {f.input_ref: f.reason for f in failures} == expected


def test_valid_urls_still_finish_next_to_bad_ones(fetch_urls):
    batch = load_manifest()["url_batch"]
    ok_urls = [e["input_ref"] for e in batch if e["expected"]["outcome"] == "ok"]

    urls = [e["input_ref"] for e in batch]
    articles, _ = fetch_urls(urls, download=fake_download_from_manifest())

    assert sorted(a.url for a in articles) == sorted(ok_urls)
    assert all(a.title and len(a.text.split()) >= 40 for a in articles)


def test_source_is_the_site_name(fetch_urls):
    url = "https://berita-a.test/ekonomi/suku-bunga-naik"
    articles, _ = fetch_urls([url], download=fake_download_from_manifest())
    assert articles[0].source and "berita-a" in articles[0].source


def test_duplicate_urls_are_downloaded_once(fetch_urls):
    url = "https://berita-a.test/ekonomi/suku-bunga-naik"
    calls = []
    download = fake_download_from_manifest(calls)
    articles, failures = fetch_urls([url, url, url], download=download)
    assert len(calls) == 1
    assert len(articles) == 1 and failures == []


def test_timeout_is_ten_seconds(fetch_urls):
    calls = []
    url = "https://berita-a.test/ekonomi/suku-bunga-naik"
    fetch_urls([url], download=fake_download_from_manifest(calls))
    assert calls[0][1] == 10


def test_a_crash_in_one_download_does_not_stop_the_batch(fetch_urls):
    good = fake_download_from_manifest()

    def flaky(url, timeout=10):
        if "berita-b" in url:
            raise ConnectionError("connection reset")
        return good(url, timeout)

    urls = [
        "https://berita-a.test/ekonomi/suku-bunga-naik",
        "https://berita-b.test/olahraga/final-piala",
    ]
    articles, failures = fetch_urls(urls, download=flaky)
    assert len(articles) == 1
    assert len(failures) == 1 and failures[0].input_ref == urls[1]
    assert failures[0].reason  # some readable message, not an empty string


def test_blank_lines_and_spaces_are_ignored(fetch_urls):
    url = "https://berita-a.test/ekonomi/suku-bunga-naik"
    messy = ["", "  " + url + "  ", "   "]
    articles, failures = fetch_urls(messy, download=fake_download_from_manifest())
    assert len(articles) == 1 and failures == []
