"""Hugging Face smolagents tools. Requires `pip install microlab-tools[smolagents]`.

    from smolagents import CodeAgent, InferenceClientModel
    from microlab_tools.smolagents import get_tools
    agent = CodeAgent(tools=get_tools(), model=InferenceClientModel())
"""
from __future__ import annotations

from typing import List, Optional

from smolagents import Tool

from ._functions import MAX_CHARS, build_functions
from ._specs import SPECS
from .client import MicroLabClient

_LIST = {"type": "array", "items": {"type": "string"}}


def _limit(what: str) -> dict:
    return {"type": "integer", "nullable": True,
            "description": f"Cut each {what} after this many characters (default {MAX_CHARS}; 0 = no limit)."}


class _MicroLabTool(Tool):
    output_type = "object"

    def __init__(self, client: Optional[MicroLabClient] = None):
        self._fn = build_functions(client or MicroLabClient())[self.name]
        super().__init__()


class WebPageToMarkdownTool(_MicroLabTool):
    name = "web_page_to_markdown"
    description = SPECS["web_page_to_markdown"]["description"] + " Returns {'results': [...]} or {'error': ...}."
    inputs = {"urls": {**_LIST, "description": "Page URLs (http/https)."}, "max_chars": _limit("page")}

    def forward(self, urls: list, max_chars: int = MAX_CHARS) -> dict:
        return self._fn(urls, max_chars=MAX_CHARS if max_chars is None else max_chars)


class PdfToTextTool(_MicroLabTool):
    name = "pdf_to_text"
    description = SPECS["pdf_to_text"]["description"] + " Returns {'results': [...]} or {'error': ...}."
    inputs = {"pdf_urls": {**_LIST, "description": "Direct links to PDF files."},
              "page_range": {"type": "string", "nullable": True, "description": "Pages, e.g. '1-5'. Empty = all."},
              "max_chars": _limit("PDF")}

    def forward(self, pdf_urls: list, page_range: str = "", max_chars: int = MAX_CHARS) -> dict:
        return self._fn(pdf_urls, page_range=page_range or "",
                        max_chars=MAX_CHARS if max_chars is None else max_chars)


class ValidateEmailsTool(_MicroLabTool):
    name = "validate_emails"
    description = SPECS["validate_emails"]["description"] + " Returns {'results': [...]} or {'error': ...}."
    inputs = {"emails": {**_LIST, "description": "Email addresses to check."}}

    def forward(self, emails: list) -> dict:
        return self._fn(emails)


def _optional(tool: str, lists: tuple, ints: tuple = ("max_results",), bools: tuple = ()) -> dict:
    out = {}
    for name, text in SPECS[tool]["args"].items():
        kind = (_LIST if name in lists else {"type": "integer"} if name in ints
                else {"type": "boolean"} if name in bools else {"type": "string"})
        out[name] = {**kind, "nullable": True, "description": text}
    return out


class SearchProductRecallsTool(_MicroLabTool):
    name = "search_product_recalls"
    description = SPECS["search_product_recalls"]["description"] + " Returns {'results': [...]} or {'error': ...}."
    inputs = _optional("search_product_recalls", ("queries", "upcs", "models", "sources"))

    def forward(self, queries: list = None, upcs: list = None, models: list = None, sources: list = None,
                date_from: str = "", max_results: int = 10) -> dict:
        return self._fn(queries, upcs=upcs, models=models, sources=sources, date_from=date_from or "",
                        max_results=max_results or 10)


class ListVehicleRecallsTool(_MicroLabTool):
    name = "list_vehicle_recalls"
    description = SPECS["list_vehicle_recalls"]["description"] + " Returns {'results': [...]} or {'error': ...}."
    inputs = _optional("list_vehicle_recalls", ("manufacturers", "keywords"), bools=("do_not_drive_only",))

    def forward(self, manufacturers: list = None, keywords: list = None, since: str = "", until: str = "",
                do_not_drive_only: bool = False, max_results: int = 10) -> dict:
        return self._fn(manufacturers, keywords=keywords, since=since or "", until=until or "",
                        do_not_drive_only=bool(do_not_drive_only), max_results=max_results or 10)


class DecodeVinTool(_MicroLabTool):
    name = "decode_vin"
    description = SPECS["decode_vin"]["description"] + " Returns {'results': [...]} or {'error': ...}."
    inputs = {"vins": {**_LIST, "description": "17-character VINs."}}

    def forward(self, vins: list) -> dict:
        return self._fn(vins)


class CompetitorGoogleAdsTool(_MicroLabTool):
    name = "competitor_google_ads"
    description = (SPECS["competitor_google_ads"]["description"]
                   + " Returns {'results': [...], 'complete': bool, 'coverage': [...]} or {'error': ...}.")
    _args = SPECS["competitor_google_ads"]["args"]
    inputs = {"competitors": {**_LIST, "description": _args["competitors"]},
              "country": {"type": "string", "nullable": True, "description": _args["country"]},
              "max_ads": {"type": "integer", "nullable": True, "description": _args["max_ads"]},
              "only_running": {"type": "boolean", "nullable": True, "description": _args["only_running"]}}

    def forward(self, competitors: list, country: str = "", max_ads: int = 10, only_running: bool = True) -> dict:
        return self._fn(competitors, country=country or "", max_ads=10 if max_ads is None else max_ads,
                        only_running=True if only_running is None else only_running)


def get_tools(client: Optional[MicroLabClient] = None) -> List[Tool]:
    c = client or MicroLabClient()
    return [T(c) for T in (WebPageToMarkdownTool, PdfToTextTool, ValidateEmailsTool, SearchProductRecallsTool,
                             ListVehicleRecallsTool, DecodeVinTool, CompetitorGoogleAdsTool)]
