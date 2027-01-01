"""Micro-API Lab tools for AI agents (LangChain, LlamaIndex, CrewAI,
Google ADK, OpenAI Agents SDK, Pydantic AI, Agno, smolagents, plain Python).

Each tool calls a pay-per-use Apify actor of Micro-API Lab and returns plain Python data.
Auth: set APIFY_API_TOKEN (free Apify plan includes $5/month of usage).
"""
from .client import (MicroLabClient, MicroLabError, competitor_google_ads, decode_vin,
                     list_vehicle_recalls, pdf_to_text, search_product_recalls, validate_emails, web_page_to_markdown)

__all__ = ["MicroLabClient", "MicroLabError", "web_page_to_markdown", "pdf_to_text", "validate_emails",
           "search_product_recalls", "list_vehicle_recalls", "decode_vin", "competitor_google_ads"]
__version__ = "0.4.0"
