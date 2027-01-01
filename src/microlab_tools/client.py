"""Zero-dependency client for the Micro-API Lab actors on Apify."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Sequence

API = "https://api.apify.com/v2"
APIFY_BASE = API + "/acts"
WAIT = 45  # seconds Apify holds one status request

ACTORS = {
    "web_page_to_markdown": "dealerstealer~html-to-markdown",
    "pdf_to_text": "dealerstealer~pdf-to-text-extractor",
    "validate_emails": "dealerstealer~email-validator-mx-check",
    "search_product_recalls": "dealerstealer~product-recalls-search-cpsc-fda-food-drugs-devices",
    "list_vehicle_recalls": "dealerstealer~nhtsa-recall-feed-new-us-vehicle-tire-child-seat-recalls",
    "decode_vin": "dealerstealer~vin-report-specs-recalls-complaints-nhtsa",
    "competitor_google_ads": "pZJg0yjKdIwENsf5f",  # datatools_lab/google-ads-transparency-competitor-ads
}

# Rough pay-per-result prices (USD), shown in tool descriptions so agents can budget.
PRICES = {
    "web_page_to_markdown": "$0.0003 per page",
    "pdf_to_text": "$0.002 per PDF",
    "validate_emails": "$0.0002 per email",
    "search_product_recalls": "$0.002 per recall found",
    "list_vehicle_recalls": "$0.001 per recall found",
    "decode_vin": "$0.0011 per VIN",
    "competitor_google_ads": "$0.00079 per ad",
}


class MicroLabError(RuntimeError):
    pass


def _as_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        parts = value.replace(",", "\n").split("\n")
        return [p.strip() for p in parts if p.strip()]
    return [str(v).strip() for v in value if str(v).strip()]


class MicroLabClient:
    def __init__(self, token: Optional[str] = None, timeout: int = 300,
                 max_charge_usd: Optional[float] = None):
        """`max_charge_usd`: the most one call may cost; the Actor stops there, so the answer can be cut short."""
        self.token = token or os.environ.get("APIFY_API_TOKEN") or os.environ.get("APIFY_TOKEN")
        self.timeout = timeout
        self._cap = "" if max_charge_usd is None else f"&maxTotalChargeUsd={float(max_charge_usd)}"

    def _request(self, method: str, url: str, payload: Any = None, timeout: Optional[int] = None) -> Any:
        if not self.token:
            raise MicroLabError("Set APIFY_API_TOKEN (Apify Console -> Settings -> API & Integrations).")
        req = urllib.request.Request(
            url,
            data=None if payload is None else json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "User-Agent": "microlab-tools/0.4.0",
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8") or "[]")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:500]
            raise MicroLabError(f"Apify returned HTTP {e.code}: {body}") from e
        except (OSError, ValueError) as e:  # network error, timeout, non-JSON body
            raise MicroLabError(f"Request to Apify failed: {e}") from e

    def run(self, actor: str, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        """One request, rows come back in the same response (Apify allows up to 300 seconds)."""
        data = self._request("POST", f"{APIFY_BASE}/{actor}/run-sync-get-dataset-items"
                                     f"?timeout={max(self.timeout - 20, 30)}{self._cap}", payload)
        if not isinstance(data, list):
            raise MicroLabError(f"Unexpected response: {str(data)[:300]}")
        return data

    def run_with_coverage(self, actor: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Start a run, wait for it, return {'rows', 'coverage', 'status'}. For slower actors that also
        report what they could not read. A run that outlives `timeout` is stopped, so it costs no more."""
        end = time.monotonic() + self.timeout
        run = self._request("POST", f"{APIFY_BASE}/{actor}/runs?waitForFinish={WAIT}"
                                    f"&timeout={max(self.timeout - 20, 30)}{self._cap}", payload, timeout=WAIT + 30)["data"]
        while run["status"] in ("READY", "RUNNING", "TIMING-OUT", "ABORTING"):
            left = int(end - time.monotonic())
            if left <= 0:
                self._request("POST", f"{API}/actor-runs/{run['id']}/abort", timeout=30)
                raise MicroLabError(f"No result after {self.timeout} s, the run was stopped. "
                                    "Ask for fewer items or raise MicroLabClient(timeout=...).")
            run = self._request("GET", f"{API}/actor-runs/{run['id']}?waitForFinish={min(WAIT, left)}",
                                timeout=WAIT + 30)["data"]
        rows_url = f"{API}/datasets/{run['defaultDatasetId']}/items?format=json"
        rows = self._request("GET", rows_url, timeout=60)
        try:
            coverage = self._request(
                "GET", f"{API}/key-value-stores/{run['defaultKeyValueStoreId']}/records/COVERAGE", timeout=30)
        except MicroLabError:  # not written, e.g. the run failed early
            coverage = None
        for _ in range(3):  # a dataset can be a few seconds behind a finished run
            if sum(1 for r in rows if r.get("valid")) >= ((coverage or {}).get("adsReturned") or 0):
                break
            time.sleep(3)
            rows = self._request("GET", rows_url, timeout=60)
        if run["status"] != "SUCCEEDED" and not rows:
            raise MicroLabError(f"Run {run['status']}: {run.get('statusMessage') or 'no details'}")
        return {"rows": rows, "coverage": coverage, "status": run["status"]}

    # --- tools -------------------------------------------------------------
    def web_page_to_markdown(self, urls: Sequence[str] | str, chunk_size: int = 0,
                             mode: str = "article", max_chars: int = 0) -> List[Dict[str, Any]]:
        """Fetch web pages and return clean Markdown (title, language, optional RAG chunks)."""
        payload: Dict[str, Any] = {"urls": _as_list(urls), "mode": mode,
                                   "outputFormat": "markdown", "dedupe": True}
        if chunk_size:
            payload.update(chunkSize=int(chunk_size), chunkOverlap=int(chunk_size) // 10)
        if max_chars:
            payload["maxCharsPerPage"] = int(max_chars)
        return self.run(ACTORS["web_page_to_markdown"], payload)

    def pdf_to_text(self, pdf_urls: Sequence[str] | str, page_range: str = "",
                    max_chars: int = 0) -> List[Dict[str, Any]]:
        """Download PDFs by URL and return their text, page count and metadata."""
        payload: Dict[str, Any] = {"pdfUrls": _as_list(pdf_urls), "dedupe": True}
        if page_range:
            payload["pageRange"] = page_range
        if max_chars:
            payload["maxCharsPerPdf"] = int(max_chars)
        return self.run(ACTORS["pdf_to_text"], payload)

    def validate_emails(self, emails: Sequence[str] | str) -> List[Dict[str, Any]]:
        """Check emails: syntax, MX records, disposable domains, typo suggestions, verdict."""
        return self.run(ACTORS["validate_emails"], {"emails": _as_list(emails), "dedupe": True})

    def search_product_recalls(self, queries: Sequence[str] | str = (), upcs: Sequence[str] | str = (),
                               models: Sequence[str] | str = (), sources: Sequence[str] | str = (),
                               date_from: str = "", max_results: int = 20) -> List[Dict[str, Any]]:
        """US recalls of consumer products (CPSC), food, drugs and medical devices (FDA).

        Nothing found = an empty list, free. That is not proof that a product is safe."""
        search = {"queries": _as_list(queries), "upcs": _as_list(upcs), "models": _as_list(models)}
        payload: Dict[str, Any] = {k: v for k, v in search.items() if v}
        if not payload:
            raise MicroLabError("Give a product or brand, a UPC, or a model number.")
        if _as_list(sources):
            payload["sources"] = _as_list(sources)
        if date_from:
            payload["dateFrom"] = date_from
        payload.update(maxResults=int(max_results), maxResultsPerSearch=min(int(max_results), 500))
        return self.run(ACTORS["search_product_recalls"], payload)

    def list_vehicle_recalls(self, manufacturers: Sequence[str] | str = (), keywords: Sequence[str] | str = (),
                             since: str = "", until: str = "", do_not_drive_only: bool = False,
                             max_results: int = 20) -> List[Dict[str, Any]]:
        """NHTSA recalls of vehicles, tires, equipment and child seats, newest first. Default: last 30 days."""
        payload: Dict[str, Any] = {"doNotDriveOnly": bool(do_not_drive_only), "onlyNew": False,
                                   "includeText": True, "maxItems": int(max_results)}
        for key, value in (("manufacturers", _as_list(manufacturers)), ("keywords", _as_list(keywords)),
                           ("since", since), ("until", until)):
            if value:
                payload[key] = value
        return self.run(ACTORS["list_vehicle_recalls"], payload)

    def decode_vin(self, vins: Sequence[str] | str, max_complaints: int = 5) -> List[Dict[str, Any]]:
        """Decode 17-character VINs with NHTSA data: specs, plus recalls and owner complaints
        for that make, model and year (not VIN-specific open-recall status)."""
        payload: Dict[str, Any] = {"vins": [v.upper() for v in _as_list(vins)]}
        if max_complaints:
            payload["maxComplaints"] = int(max_complaints)
        else:  # much faster for popular models
            payload["includeComplaints"] = False
        return self.run(ACTORS["decode_vin"], payload)

    def competitor_google_ads(self, competitors: Sequence[str] | str, country: str = "", max_ads: int = 10,
                              only_running: bool = True, read_text: bool = True) -> Dict[str, Any]:
        """Google ads of competitors from the Ads Transparency Center.

        Returns {'rows': ads, 'coverage': what was and was not read, 'status': run status}. A competitor
        without ads gives a free row with 'valid': False and the reason in 'error'.
        In a string, separate competitors with new lines (company names contain commas)."""
        if isinstance(competitors, str):
            competitors = competitors.split("\n")
        payload: Dict[str, Any] = {"targets": _as_list(list(competitors)), "maxAdsPerTarget": int(max_ads),
                                   "onlyRunning": bool(only_running), "includeAdText": bool(read_text),
                                   "includeDetails": False}
        if country:
            payload["country"] = country
        return self.run_with_coverage(ACTORS["competitor_google_ads"], payload)


_default: Optional[MicroLabClient] = None


def _client() -> MicroLabClient:
    global _default
    if _default is None:
        _default = MicroLabClient()
    return _default


def web_page_to_markdown(urls, chunk_size: int = 0, mode: str = "article", max_chars: int = 0):
    return _client().web_page_to_markdown(urls, chunk_size=chunk_size, mode=mode, max_chars=max_chars)


def pdf_to_text(pdf_urls, page_range: str = "", max_chars: int = 0):
    return _client().pdf_to_text(pdf_urls, page_range=page_range, max_chars=max_chars)


def validate_emails(emails):
    return _client().validate_emails(emails)


def search_product_recalls(queries=(), upcs=(), models=(), sources=(), date_from: str = "", max_results: int = 20):
    return _client().search_product_recalls(queries, upcs=upcs, models=models, sources=sources,
                                            date_from=date_from, max_results=max_results)


def list_vehicle_recalls(manufacturers=(), keywords=(), since: str = "", until: str = "",
                         do_not_drive_only: bool = False, max_results: int = 20):
    return _client().list_vehicle_recalls(manufacturers, keywords=keywords, since=since, until=until,
                                          do_not_drive_only=do_not_drive_only, max_results=max_results)


def decode_vin(vins, max_complaints: int = 5):
    return _client().decode_vin(vins, max_complaints=max_complaints)


def competitor_google_ads(competitors, country: str = "", max_ads: int = 10, only_running: bool = True,
                          read_text: bool = True):
    return _client().competitor_google_ads(competitors, country=country, max_ads=max_ads,
                                           only_running=only_running, read_text=read_text)
