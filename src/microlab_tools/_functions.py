"""Plain typed functions for frameworks that build the tool schema from a function signature
(Google ADK, OpenAI Agents SDK, Pydantic AI, Agno, smolagents).

Compared with the raw client they are safer inside an agent loop: long texts are cut
(`truncated: true` tells the model so), recall texts are shortened, and API errors come back
as {"error": ...} instead of an exception that would stop the run.
"""
from __future__ import annotations

import inspect
from typing import Any, Callable, Dict, List, Optional

from ._specs import SPECS
from .client import MicroLabClient, MicroLabError

MAX_CHARS = 20000
MAX_RECALLS = 10
MAX_COMPETITORS = 10
MAX_ADS = 50
MAX_FOUND = 100
AD_FIELDS = ("target", "advertiserName", "format", "headline", "description", "displayUrl", "landingUrl", "videoUrl",
             "firstShown", "lastShown", "daysRunning", "stillRunning", "adUrl")


def _clip(value: Any, limit: int) -> Any:
    return value[:limit] + "..." if isinstance(value, str) and len(value) > limit else value


def _short(row: Dict[str, Any], keep: tuple, clip: Dict[str, int]) -> Dict[str, Any]:
    """Keep the useful fields and cut long texts. Rows that report a problem stay whole."""
    if row.get("valid") is not False:
        row = {**{k: row.get(k) for k in keep}, **{k: _clip(row.get(k), n) for k, n in clip.items()}}
    return {k: v for k, v in row.items() if v not in (None, "", [])}


def _product_recall(row: Dict[str, Any]) -> Dict[str, Any]:
    return _short(row, ("source", "recallId", "date", "product", "company", "classification", "status", "units",
                        "models", "upcs", "injuries", "matchedInput", "matchType", "url"),
                  {"hazard": 500, "remedy": 500, "description": 500, "codeInfo": 1000})


def _vehicle_recall(row: Dict[str, Any]) -> Dict[str, Any]:
    return _short(row, ("nhtsaId", "reportReceivedDate", "manufacturer", "subject", "component", "recallType",
                        "potentiallyAffected", "doNotDrive", "parkOutside", "url"),
                  {"defectSummary": 500, "consequenceSummary": 300, "correctiveAction": 400})


def _compact_vin(row: Dict[str, Any]) -> Dict[str, Any]:
    recalls = row.get("recalls")
    if not isinstance(recalls, dict) or not isinstance(recalls.get("items"), list):
        return row
    items = sorted(recalls["items"], key=lambda r: r.get("date") or "", reverse=True)
    items.sort(key=lambda r: not (r.get("parkIt") or r.get("parkOutside")))  # "do not drive" first, then newest
    short = [{k: r.get(k) for k in ("campaign", "date", "component", "consequence", "parkIt", "parkOutside")}
             for r in items[:MAX_RECALLS]]
    return {**row, "recalls": {**recalls, "items": short, "itemsShown": len(short),
                               "itemsOmitted": max(len(items) - len(short), 0)}}


def _compact_ads(out: Dict[str, Any]) -> Dict[str, Any]:
    ads = []
    for row in out["rows"]:
        if not row.get("valid"):
            continue
        ad = {k: row[k] for k in AD_FIELDS if row.get(k) is not None}
        if not row.get("headline") and row.get("adText"):  # image ads: only the words read from the picture
            ad["adText"] = row["adText"][:500]
        ads.append(ad)
    cov = out["coverage"]
    if not cov:
        return {"results": ads, "complete": False,
                "coverage": f"Unknown: the run ended as {out['status']} without a report."}
    lines = [{"competitor": x.get("target"), "adsReturned": x.get("adsReturned"),
              "readToTheEnd": x.get("readToTheEnd"), "googleEstimate": x.get("googleEstimate"),
              "reason": x.get("reason")} for x in cov.get("lines") or []]
    res = {"results": ads, "complete": bool(cov.get("complete")) and out["status"] == "SUCCEEDED", "coverage": lines}
    for key in ("notChecked", "unreadableLines"):
        if cov.get(key):
            res[key] = cov[key]
    return res


def _guard(call: Callable[[], List[Dict[str, Any]]]) -> Dict[str, Any]:
    try:
        return {"results": call()}
    except MicroLabError as e:
        return {"error": str(e)}


def _found(call: Callable[[int], List[Dict[str, Any]]], max_results: int) -> Dict[str, Any]:
    """Recall searches: tell the model when the list was cut by the limit."""
    n = min(max(int(max_results or 10), 1), MAX_FOUND)
    res = _guard(lambda: call(n))
    found = [r for r in res.get("results", []) if r.get("valid") is not False]
    if len(found) >= n:
        res["note"] = f"The limit of {n} was reached, there can be more recalls."
    return res


def build_functions(client: MicroLabClient) -> Dict[str, Callable[..., Dict[str, Any]]]:
    def web_page_to_markdown(urls: List[str], max_chars: int = MAX_CHARS) -> Dict[str, Any]:
        return _guard(lambda: client.web_page_to_markdown(urls, max_chars=max_chars))

    def pdf_to_text(pdf_urls: List[str], page_range: str = "", max_chars: int = MAX_CHARS) -> Dict[str, Any]:
        return _guard(lambda: client.pdf_to_text(pdf_urls, page_range=page_range, max_chars=max_chars))

    def validate_emails(emails: List[str]) -> Dict[str, Any]:
        return _guard(lambda: client.validate_emails(emails))

    def search_product_recalls(queries: List[str] = None, upcs: List[str] = None, models: List[str] = None,
                               sources: List[str] = None, date_from: str = "",
                               max_results: int = 10) -> Dict[str, Any]:
        return _found(lambda n: [_product_recall(r) for r in client.search_product_recalls(
            queries, upcs=upcs, models=models, sources=sources, date_from=date_from, max_results=n)], max_results)

    def list_vehicle_recalls(manufacturers: List[str] = None, keywords: List[str] = None, since: str = "",
                             until: str = "", do_not_drive_only: bool = False,
                             max_results: int = 10) -> Dict[str, Any]:
        return _found(lambda n: [_vehicle_recall(r) for r in client.list_vehicle_recalls(
            manufacturers, keywords=keywords, since=since, until=until, do_not_drive_only=do_not_drive_only,
            max_results=n)], max_results)

    def decode_vin(vins: List[str]) -> Dict[str, Any]:
        return _guard(lambda: [_compact_vin(r) for r in client.decode_vin(vins, max_complaints=0)])

    def competitor_google_ads(competitors: List[str], country: str = "", max_ads: int = 10,
                              only_running: bool = True) -> Dict[str, Any]:
        if isinstance(competitors, str):
            competitors = competitors.split("\n")
        names = [c.strip() for c in competitors if c and c.strip()]
        if not 1 <= len(names) <= MAX_COMPETITORS:
            return {"error": f"Give 1 to {MAX_COMPETITORS} competitors per call, got {len(names)}."}
        try:
            return _compact_ads(client.competitor_google_ads(
                names, country=country or "", max_ads=min(max(int(max_ads), 1), MAX_ADS), only_running=only_running))
        except MicroLabError as e:
            return {"error": str(e)}

    docs = {
        "web_page_to_markdown": {"urls": "Page URLs (http/https).",
                                 "max_chars": "Cut each page after this many characters; 0 = no limit."},
        "pdf_to_text": {"pdf_urls": "Direct links to PDF files.",
                        "page_range": "Pages to extract, e.g. '1-5' or '1,3,7'. Empty = all pages.",
                        "max_chars": "Cut each PDF after this many characters; 0 = no limit."},
        "validate_emails": {"emails": "Email addresses to check."},
        "search_product_recalls": SPECS["search_product_recalls"]["args"],
        "list_vehicle_recalls": SPECS["list_vehicle_recalls"]["args"],
        "decode_vin": {"vins": "17-character VINs."},
        "competitor_google_ads": SPECS["competitor_google_ads"]["args"],
    }
    fns = {f.__name__: f for f in (web_page_to_markdown, pdf_to_text, validate_emails, search_product_recalls,
                                    list_vehicle_recalls, decode_vin,
                                    competitor_google_ads)}
    for name, fn in fns.items():
        args = "\n".join(f"    {k}: {v}" for k, v in docs[name].items())
        fn.__doc__ = (f"{SPECS[name]['description']}\n\nArgs:\n{args}\n\n"
                      "Returns:\n    A dict with 'results' (a list of rows) or 'error'.\n")
        # Real types instead of strings, so every framework can read the signature.
        fn.__annotations__ = {k: _TYPES.get(k, str) for k in docs[name]}
        for k, p in inspect.signature(fn).parameters.items():
            if p.default is None:
                fn.__annotations__[k] = Optional[List[str]]
        fn.__annotations__["return"] = Dict[str, Any]
    return fns


_TYPES = {"urls": List[str], "pdf_urls": List[str], "emails": List[str], "vins": List[str], "max_chars": int,
          "competitors": List[str], "max_ads": int, "only_running": bool,
          "do_not_drive_only": bool, "max_results": int}
