"""CrewAI tools. Requires `pip install microlab-tools[crewai]`.

    from microlab_tools.crewai import WebPageToMarkdownTool, PdfToTextTool, ValidateEmailsTool
    researcher = Agent(role="Researcher", tools=[WebPageToMarkdownTool(), PdfToTextTool()], ...)
"""
from __future__ import annotations

import json
from typing import List, Type, Union

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from ._functions import build_functions
from ._specs import SPECS
from .client import MicroLabClient

S = SPECS


class _WebArgs(BaseModel):
    urls: Union[List[str], str] = Field(..., description=S["web_page_to_markdown"]["args"]["urls"])
    chunk_size: int = Field(0, description=S["web_page_to_markdown"]["args"]["chunk_size"])


class _PdfArgs(BaseModel):
    pdf_urls: Union[List[str], str] = Field(..., description=S["pdf_to_text"]["args"]["pdf_urls"])
    page_range: str = Field("", description=S["pdf_to_text"]["args"]["page_range"])


class _EmailArgs(BaseModel):
    emails: Union[List[str], str] = Field(..., description=S["validate_emails"]["args"]["emails"])


class _VinArgs(BaseModel):
    vins: Union[List[str], str] = Field(..., description=S["decode_vin"]["args"]["vins"])


class _ProductRecallArgs(BaseModel):
    queries: Union[List[str], str, None] = Field(None, description=S["search_product_recalls"]["args"]["queries"])
    upcs: Union[List[str], str, None] = Field(None, description=S["search_product_recalls"]["args"]["upcs"])
    models: Union[List[str], str, None] = Field(None, description=S["search_product_recalls"]["args"]["models"])
    sources: Union[List[str], str, None] = Field(None, description=S["search_product_recalls"]["args"]["sources"])
    date_from: str = Field("", description=S["search_product_recalls"]["args"]["date_from"])
    max_results: int = Field(10, description=S["search_product_recalls"]["args"]["max_results"])


class _VehicleRecallArgs(BaseModel):
    manufacturers: Union[List[str], str, None] = Field(
        None, description=S["list_vehicle_recalls"]["args"]["manufacturers"])
    keywords: Union[List[str], str, None] = Field(None, description=S["list_vehicle_recalls"]["args"]["keywords"])
    since: str = Field("", description=S["list_vehicle_recalls"]["args"]["since"])
    until: str = Field("", description=S["list_vehicle_recalls"]["args"]["until"])
    do_not_drive_only: bool = Field(False, description=S["list_vehicle_recalls"]["args"]["do_not_drive_only"])
    max_results: int = Field(10, description=S["list_vehicle_recalls"]["args"]["max_results"])


class _AdsArgs(BaseModel):
    competitors: Union[List[str], str] = Field(..., description=S["competitor_google_ads"]["args"]["competitors"])
    country: str = Field("", description=S["competitor_google_ads"]["args"]["country"])
    max_ads: int = Field(10, description=S["competitor_google_ads"]["args"]["max_ads"])
    only_running: bool = Field(True, description=S["competitor_google_ads"]["args"]["only_running"])


class WebPageToMarkdownTool(BaseTool):
    name: str = "web_page_to_markdown"
    description: str = S["web_page_to_markdown"]["description"]
    args_schema: Type[BaseModel] = _WebArgs

    def _run(self, urls, chunk_size: int = 0) -> str:
        return json.dumps(MicroLabClient().web_page_to_markdown(urls, chunk_size=chunk_size), ensure_ascii=False)


class PdfToTextTool(BaseTool):
    name: str = "pdf_to_text"
    description: str = S["pdf_to_text"]["description"]
    args_schema: Type[BaseModel] = _PdfArgs

    def _run(self, pdf_urls, page_range: str = "") -> str:
        return json.dumps(MicroLabClient().pdf_to_text(pdf_urls, page_range=page_range), ensure_ascii=False)


class ValidateEmailsTool(BaseTool):
    name: str = "validate_emails"
    description: str = S["validate_emails"]["description"]
    args_schema: Type[BaseModel] = _EmailArgs

    def _run(self, emails) -> str:
        return json.dumps(MicroLabClient().validate_emails(emails), ensure_ascii=False)


class SearchProductRecallsTool(BaseTool):
    name: str = "search_product_recalls"
    description: str = S["search_product_recalls"]["description"]
    args_schema: Type[BaseModel] = _ProductRecallArgs

    def _run(self, **kwargs) -> str:
        return json.dumps(build_functions(MicroLabClient())[self.name](**kwargs), ensure_ascii=False)


class ListVehicleRecallsTool(BaseTool):
    name: str = "list_vehicle_recalls"
    description: str = S["list_vehicle_recalls"]["description"]
    args_schema: Type[BaseModel] = _VehicleRecallArgs

    def _run(self, **kwargs) -> str:
        return json.dumps(build_functions(MicroLabClient())[self.name](**kwargs), ensure_ascii=False)


class DecodeVinTool(BaseTool):
    name: str = "decode_vin"
    description: str = S["decode_vin"]["description"]
    args_schema: Type[BaseModel] = _VinArgs

    def _run(self, vins) -> str:
        return json.dumps(build_functions(MicroLabClient())["decode_vin"](vins), ensure_ascii=False)


class CompetitorGoogleAdsTool(BaseTool):
    name: str = "competitor_google_ads"
    description: str = S["competitor_google_ads"]["description"]
    args_schema: Type[BaseModel] = _AdsArgs

    def _run(self, competitors, country: str = "", max_ads: int = 10, only_running: bool = True) -> str:
        fn = build_functions(MicroLabClient())["competitor_google_ads"]
        return json.dumps(fn(competitors, country=country, max_ads=max_ads, only_running=only_running),
                          ensure_ascii=False)
