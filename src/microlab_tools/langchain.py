"""LangChain tools. Requires `pip install microlab-tools[langchain]`.

    from microlab_tools.langchain import get_tools
    agent = create_agent("openai:gpt-5-mini", get_tools())
"""
from __future__ import annotations

from typing import List, Optional, Union

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from ._functions import build_functions
from ._specs import SPECS
from .client import MicroLabClient

S = SPECS


class _WebArgs(BaseModel):
    urls: Union[List[str], str] = Field(description=S["web_page_to_markdown"]["args"]["urls"])
    chunk_size: int = Field(0, description=S["web_page_to_markdown"]["args"]["chunk_size"])
    mode: str = Field("article", description=S["web_page_to_markdown"]["args"]["mode"])


class _PdfArgs(BaseModel):
    pdf_urls: Union[List[str], str] = Field(description=S["pdf_to_text"]["args"]["pdf_urls"])
    page_range: str = Field("", description=S["pdf_to_text"]["args"]["page_range"])


class _EmailArgs(BaseModel):
    emails: Union[List[str], str] = Field(description=S["validate_emails"]["args"]["emails"])


class _VinArgs(BaseModel):
    vins: Union[List[str], str] = Field(description=S["decode_vin"]["args"]["vins"])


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
    competitors: Union[List[str], str] = Field(description=S["competitor_google_ads"]["args"]["competitors"])
    country: str = Field("", description=S["competitor_google_ads"]["args"]["country"])
    max_ads: int = Field(10, description=S["competitor_google_ads"]["args"]["max_ads"])
    only_running: bool = Field(True, description=S["competitor_google_ads"]["args"]["only_running"])


def get_tools(client: Optional[MicroLabClient] = None) -> List[StructuredTool]:
    c = client or MicroLabClient()
    return [
        StructuredTool.from_function(func=c.web_page_to_markdown, name="web_page_to_markdown",
                                     description=S["web_page_to_markdown"]["description"], args_schema=_WebArgs),
        StructuredTool.from_function(func=c.pdf_to_text, name="pdf_to_text",
                                     description=S["pdf_to_text"]["description"], args_schema=_PdfArgs),
        StructuredTool.from_function(func=c.validate_emails, name="validate_emails",
                                     description=S["validate_emails"]["description"], args_schema=_EmailArgs),
        StructuredTool.from_function(func=build_functions(c)["search_product_recalls"], name="search_product_recalls",
                                     description=S["search_product_recalls"]["description"],
                                     args_schema=_ProductRecallArgs),
        StructuredTool.from_function(func=build_functions(c)["list_vehicle_recalls"], name="list_vehicle_recalls",
                                     description=S["list_vehicle_recalls"]["description"],
                                     args_schema=_VehicleRecallArgs),
        StructuredTool.from_function(func=build_functions(c)["decode_vin"], name="decode_vin",
                                     description=S["decode_vin"]["description"], args_schema=_VinArgs),
        StructuredTool.from_function(func=build_functions(c)["competitor_google_ads"], name="competitor_google_ads",
                                     description=S["competitor_google_ads"]["description"], args_schema=_AdsArgs),
    ]
