# Changelog

## 0.4.0
- New tools in every adapter: `search_product_recalls` (CPSC and FDA) and `list_vehicle_recalls` (NHTSA).
- New adapter: Agno (`MicroLabTools`).
- `MicroLabClient(max_charge_usd=...)`: the most one call may cost.
- Agent versions of `decode_vin` no longer load owner complaints, which took most of the time, and list "do not drive" recalls first. `decode_vin(...)` in plain Python still returns complaints.

## 0.3.0 (not on PyPI, part of 0.4.0)
- New tool: `competitor_google_ads` in every adapter. Ads from the Google Ads Transparency Center with text and dates, plus a report that says whether the whole list was read.
- Runs of this tool are polled, not held in one request, and are stopped on timeout.

## 0.2.0 (not on PyPI, part of 0.4.0)
- New adapters: Google ADK (`MicroLabToolset`), OpenAI Agents SDK, Pydantic AI, smolagents.
- New tool: `decode_vin` (specs, recalls and complaints from NHTSA), in every adapter.
- `max_chars` for `web_page_to_markdown` and `pdf_to_text`.
- Network errors and timeouts now raise `MicroLabError` instead of raw `urllib` errors.

## 0.1.0
- First release: LangChain, LlamaIndex, CrewAI, custom GPT schema.
