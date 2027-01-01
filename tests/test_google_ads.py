"""competitor_google_ads against a small fake of the Apify API. Rows follow a live run of 28.12.2026."""
import io
import json
import urllib.error
from unittest import mock

import pytest

import microlab_tools.client as c
from microlab_tools._functions import build_functions

AD = {"valid": True, "target": "freshbooks.com", "advertiserName": "2ndSite Inc.", "format": "TEXT",
      "headline": "Doc, Sheet, PDF formats", "description": "Create & send custom invoices", "displayUrl": None,
      "previewUrl": "https://x/" + "a" * 2000, "adText": "long", "daysRunning": 97, "stillRunning": True}
IMG = {**AD, "format": "IMAGE", "headline": None, "adText": "w" * 900}
NONE = {"valid": False, "target": "no-ads.com", "error": "Google lists no ads for this website."}
COV = {"complete": False, "adsReturned": 2, "notChecked": [], "lines": [
    {"target": "freshbooks.com", "readToTheEnd": False, "adsReturned": 2, "googleEstimate": {"min": 500, "max": 600},
     "reason": "the limit was reached"},
    {"target": "no-ads.com", "readToTheEnd": True, "adsReturned": 0, "googleEstimate": None, "reason": "no ads"}]}


class Api:
    def __init__(self, statuses=("RUNNING", "SUCCEEDED"), coverage=COV, rows=(AD, IMG, NONE), late=0):
        self.statuses, self.coverage, self.rows, self.late, self.calls = list(statuses), coverage, list(rows), late, []

    def __call__(self, req, timeout):
        url = req.full_url
        self.calls.append((req.get_method(), url, json.loads(req.data) if req.data else None))
        if "/items" in url:
            self.late -= 1
            data = [] if self.late >= 0 else self.rows
        elif "/records/COVERAGE" in url:
            if self.coverage is None:
                raise urllib.error.HTTPError(url, 404, "nf", {}, io.BytesIO(b"{}"))
            data = self.coverage
        else:
            st = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
            data = {"data": {"id": "R", "status": st, "defaultDatasetId": "D", "defaultKeyValueStoreId": "K",
                             "statusMessage": "msg"}}
        r = mock.MagicMock()
        r.__enter__.return_value.read.return_value = json.dumps(data).encode()
        return r


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(c.time, "sleep", lambda s: None)


def call(api, *a, timeout=300, **k):
    with mock.patch("urllib.request.urlopen", api):
        return build_functions(c.MicroLabClient(token="T", timeout=timeout))["competitor_google_ads"](*a, **k)


def test_result_is_short_and_says_what_is_missing():
    api = Api()
    r = call(api, ["freshbooks.com", "no-ads.com"], country="US", max_ads=2)
    assert api.calls[0][2] == {"targets": ["freshbooks.com", "no-ads.com"], "maxAdsPerTarget": 2, "country": "US",
                               "onlyRunning": True, "includeAdText": True, "includeDetails": False}
    assert len(r["results"]) == 2 and "previewUrl" not in r["results"][0] and "adText" not in r["results"][0]
    assert len(r["results"][1]["adText"]) == 500
    assert r["complete"] is False and r["coverage"][0]["googleEstimate"]["max"] == 600
    assert r["coverage"][1]["reason"] == "no ads"


def test_company_name_with_comma_stays_whole():
    api = Api()
    call(api, "Nike, Inc.\nhubspot.com")
    assert api.calls[0][2]["targets"] == ["Nike, Inc.", "hubspot.com"] and "country" not in api.calls[0][2]


def test_limits():
    api = Api()
    assert "error" in call(api, []) and "error" in call(api, ["x.com"] * 11) and api.calls == []
    call(api, ["x.com"], max_ads=5000)
    assert api.calls[0][2]["maxAdsPerTarget"] == 50


def test_late_dataset_is_read_again():
    assert len(call(Api(late=1), ["freshbooks.com"])["results"]) == 2


def test_no_report_is_never_complete():
    r = call(Api(statuses=["TIMED-OUT"], coverage=None), ["freshbooks.com"])
    assert r["complete"] is False and len(r["results"]) == 2 and "TIMED-OUT" in r["coverage"]


def test_failed_run_without_rows_is_an_error():
    assert "FAILED" in call(Api(statuses=["FAILED"], coverage=None, rows=[]), ["freshbooks.com"])["error"]


def test_run_is_stopped_on_client_timeout():
    api = Api(statuses=["RUNNING"])
    r = call(api, ["freshbooks.com"], timeout=0)
    assert "stopped" in r["error"] and api.calls[-1][:2] == ("POST", "https://api.apify.com/v2/actor-runs/R/abort")


def test_frameworks_run_the_tool():
    ran = 0
    client = c.MicroLabClient(token="T")
    args = {"competitors": ["freshbooks.com"], "country": "US", "max_ads": 2}
    with mock.patch("urllib.request.urlopen", Api()):
        for mod in ("langchain", "llama_index", "smolagents", "crewai"):
            try:
                m = __import__(f"microlab_tools.{mod}", fromlist=["x"])
            except ImportError:
                continue
            if mod == "langchain":
                t = {x.name: x for x in m.get_tools(client)}
                out = t["competitor_google_ads"].invoke(args)
            elif mod == "llama_index":
                t = {x.metadata.name: x for x in m.get_tools(client)}
                out = t["competitor_google_ads"].call(**args).raw_output
            elif mod == "smolagents":
                out = m.CompetitorGoogleAdsTool(client)(**args)
            else:
                with mock.patch.dict("os.environ", {"APIFY_API_TOKEN": "T"}):
                    out = json.loads(m.CompetitorGoogleAdsTool().run(**args))
            assert out["results"][0]["headline"] == "Doc, Sheet, PDF formats", mod
            ran += 1
    if not ran:
        pytest.skip("no framework installed")
