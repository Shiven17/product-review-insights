import json

from review_insights import download


class FakeResp:
    def __init__(self, rows, status=200):
        self.rows, self.status = rows, status

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def raise_for_status(self):
        if self.status >= 400:
            import requests
            raise requests.HTTPError(str(self.status))

    def iter_lines(self, decode_unicode=True):
        for r in self.rows:
            yield json.dumps(r)
        yield ""


class FakeSession:
    def __init__(self, by_url):
        self.by_url, self.urls = by_url, []

    def get(self, url, stream=True, timeout=60):
        self.urls.append(url)
        return self.by_url.get(url, FakeResp([], status=404))


def test_download_reviews_stops_at_limit(tmp_path):
    rows = [{"parent_asin": f"P{i}", "text": "x"} for i in range(10)]
    s = FakeSession({download.review_url("Appliances"): FakeResp(rows)})
    out = tmp_path / "r.jsonl"
    assert download.download_reviews("Appliances", 4, out, s) == 4
    assert download.parent_asins(out) == {"P0", "P1", "P2", "P3"}


def test_download_meta_falls_back_to_second_name_and_filters(tmp_path):
    urls = download.meta_urls("Appliances")
    rows = [{"parent_asin": "P1"}, {"parent_asin": "Z"}, {"parent_asin": "P2"}]
    s = FakeSession({urls[1]: FakeResp(rows)})
    out = tmp_path / "m.jsonl"
    assert download.download_meta("Appliances", {"P1", "P2"}, out, s) == 2
    assert s.urls == urls  # tried the first name, got 404, used the second
    assert out.read_text().count("parent_asin") == 2
