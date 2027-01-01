# microlab-tools: US recalls, VIN, competitor-ads, web, PDF and email tools for AI agents

Seven tools an agent usually lacks, ready for **LangChain**, **LlamaIndex**, **CrewAI**, **Google ADK**, **OpenAI Agents SDK**, **Pydantic AI**, **Agno**, **smolagents**, plain Python or a custom GPT:

| Tool | What it does | Price |
|---|---|---|
| `search_product_recalls` | product, brand, UPC or model -> US recalls from CPSC and FDA, with hazard and remedy | $0.002 / recall found |
| `list_vehicle_recalls` | manufacturer, keyword, dates -> new NHTSA recalls of vehicles, tires, child seats | $0.001 / recall found |
| `web_page_to_markdown` | URL -> clean Markdown (boilerplate removed), title, language, optional RAG chunks | $0.0003 / page |
| `pdf_to_text` | PDF URL -> text, page count, metadata | $0.002 / PDF |
| `validate_emails` | syntax + MX + disposable + typo suggestion -> valid / risky / invalid | $0.0002 / email |
| `decode_vin` | US VIN -> year, make, model, engine, plus NHTSA recalls and owner complaints for that model | $0.0011 / VIN |
| `competitor_google_ads` | website, company name or advertiser ID -> the Google ads shown, with text, dates and days running | $0.00079 / ad |

You pay per result with your own [Apify](https://apify.com) account, plus Apify's run start fee ($0.00005 to $0.0001 per call). Apify's free plan includes $5 of usage a month. No subscription. Web pages are fetched without a browser, so pages that need JavaScript come back empty (and free).

## Install
```bash
pip install microlab-tools                 # plain Python, zero dependencies
pip install "microlab-tools[langchain]"    # + LangChain / LangGraph tools
pip install "microlab-tools[llama-index]"  # + LlamaIndex FunctionTools
pip install "microlab-tools[crewai]"       # + CrewAI BaseTools
pip install "microlab-tools[google-adk]"   # + Google ADK toolset
pip install "microlab-tools[openai-agents]"
pip install "microlab-tools[pydantic-ai]"
pip install "microlab-tools[agno]"
pip install "microlab-tools[smolagents]"
export APIFY_API_TOKEN=apify_api_...       # Apify Console -> Settings -> API & Integrations
```

## LangChain / LangGraph
```python
from langchain.agents import create_agent
from microlab_tools.langchain import get_tools
agent = create_agent("openai:gpt-5-mini", get_tools())
```

## Google ADK
```python
from google.adk.agents import Agent
from microlab_tools.google_adk import MicroLabToolset
root_agent = Agent(model="gemini-flash-latest", name="reader", tools=[MicroLabToolset()])
# only some tools: MicroLabToolset(tool_filter=["decode_vin"])
```

## OpenAI Agents SDK
```python
from agents import Agent, Runner
from microlab_tools.openai_agents import get_tools
agent = Agent(name="Reader", tools=get_tools())
print(Runner.run_sync(agent, "Summarize https://arxiv.org/abs/1706.03762").final_output)
```

## Pydantic AI
```python
from pydantic_ai import Agent
from microlab_tools.pydantic_ai import get_toolset
agent = Agent("openai:gpt-5-mini", toolsets=[get_toolset()])
```

## Agno
```python
from agno.agent import Agent
from agno.models.openai import OpenAIResponses
from microlab_tools.agno import MicroLabTools
agent = Agent(model=OpenAIResponses(id="gpt-5-mini"), tools=[MicroLabTools(include_tools=["search_product_recalls"])])
agent.print_response("Has the Belecoo 535-S stroller been recalled in the US?")
```

## smolagents
```python
from smolagents import CodeAgent, InferenceClientModel
from microlab_tools.smolagents import get_tools
agent = CodeAgent(tools=get_tools(), model=InferenceClientModel())
```

## LlamaIndex
```python
from llama_index.core.agent.workflow import FunctionAgent
from microlab_tools.llama_index import get_tools
agent = FunctionAgent(tools=get_tools(), llm=llm)
```

## CrewAI
```python
from microlab_tools.crewai import WebPageToMarkdownTool, PdfToTextTool, ValidateEmailsTool
researcher = Agent(role="Researcher", tools=[WebPageToMarkdownTool(), PdfToTextTool()], ...)
# also: SearchProductRecallsTool, ListVehicleRecallsTool, DecodeVinTool, CompetitorGoogleAdsTool
```

## Plain Python
```python
from microlab_tools import validate_emails
validate_emails(["bob@gmial.com"])
# [{"input": "bob@gmial.com", "verdict": "risky", "hasMx": false, "didYouMean": "bob@gmail.com", ...}]  (live output 20.12.2026)
```

```python
from microlab_tools import decode_vin
r = decode_vin("1HGCM82633A004352")[0]
r["vehicle"]["year"], r["vehicle"]["make"], r["vehicle"]["model"], r["recalls"]["count"]
# ('2003', 'HONDA', 'Accord', 24)   (live output 24.12.2026)
```
Recalls and complaints are for the make, model and year. They do not show whether a recall is still open on that exact car: check [nhtsa.gov/recalls](https://www.nhtsa.gov/recalls).

## Recalls: products and vehicles
```python
from microlab_tools import list_vehicle_recalls, search_product_recalls
r = search_product_recalls("Belecoo stroller")[0]
r["date"], r["product"], r["source"], r["remedyOptions"]
# ('2020-07-02', 'Belecoo 535-S Baby Strollers', 'CPSC', ['Refund'])   (live output 01.01.2027)

r = list_vehicle_recalls("Ford", since="2026-12-01", max_results=2)[0]
r["nhtsaId"], r["reportReceivedDate"], r["subject"], r["potentiallyAffected"]
# ('26V843000', '2026-12-23', 'Windshield Wipers May Fail', 20038)   (live output 01.01.2027)
```
An empty list is free, and it is not proof that a product is safe: names differ, and FDA publishes its reports with a delay. USDA recalls of meat and poultry are not included. Agent tools add a `note` when the limit was reached.

## Limit what one call may cost
```python
from microlab_tools import MicroLabClient
client = MicroLabClient(max_charge_usd=0.05)   # get_tools(client), MicroLabTools(client), MicroLabToolset(client)...
```
The run stops at that amount, so a big request can come back incomplete.

## Competitor ads: does the agent know what it did not see?
```python
from microlab_tools import competitor_google_ads
r = competitor_google_ads(["freshbooks.com"], country="US", max_ads=8)
for ad in r["rows"]:
    print(ad.get("daysRunning"), ad.get("advertiserName"), ad.get("headline"))
print(r["coverage"]["complete"], r["coverage"]["lines"][0]["googleEstimate"])
# False {'min': 500, 'max': 600}   (live data 28.12.2026)
```
Eight ads came back, Google itself estimates 500 to 600. The agent versions of the tool return the same facts as `complete` and `coverage`, so the model can say "8 of about 500" instead of "they run 8 ads". A competitor without ads is free and gets a reason.

- Ads that lead to a website can belong to other advertisers (partners, affiliates): look at `advertiserName`.
- Ad text is read from Google's preview or from the ad picture, so small reading errors happen. Non-Latin text is not read.
- A call takes from a few seconds to 3 minutes, longer when Google asks to slow down. Agent tools take up to 10 competitors and 50 ads each per call.
- Data comes from the public [Google Ads Transparency Center](https://adstransparency.google.com). This package is not affiliated with Google.

## Built for agent loops
The Google ADK, OpenAI Agents SDK, Pydantic AI, Agno and smolagents tools:
- cut pages and PDFs at 20,000 characters by default (`max_chars`), and mark the row `truncated: true`;
- return `{"error": "..."}` on API or network errors, so one bad call does not stop the run.

In every framework `decode_vin` keeps 10 recalls ("do not drive" first, then the newest) without the long texts and says how many were left out. Owner complaints are left out too. The plain Python client returns everything.

## Custom GPT (OpenAI Actions)
Paste [`gpt-actions/openapi.yaml`](gpt-actions/openapi.yaml) into *Configure -> Actions*, auth = API Key / Bearer / your Apify token. See [`gpt-actions/INSTRUCTIONS.md`](gpt-actions/INSTRUCTIONS.md).

## How it works
Six tools are one `POST https://api.apify.com/v2/acts/dealerstealer~<actor>/run-sync-get-dataset-items`: results come back in the same request (up to ~5 min). `competitor_google_ads` starts a run, waits for it and reads the rows and the coverage report. Actors:
[product-recalls](https://apify.com/dealerstealer/product-recalls-search-cpsc-fda-food-drugs-devices) ·
[nhtsa-recall-feed](https://apify.com/dealerstealer/nhtsa-recall-feed-new-us-vehicle-tire-child-seat-recalls) ·
[html-to-markdown](https://apify.com/dealerstealer/html-to-markdown) ·
[pdf-to-text-extractor](https://apify.com/dealerstealer/pdf-to-text-extractor) ·
[email-validator-mx-check](https://apify.com/dealerstealer/email-validator-mx-check) ·
[vin-report](https://apify.com/dealerstealer/vin-report-specs-recalls-complaints-nhtsa) ·
[google-ads-transparency-competitor-ads](https://apify.com/datatools_lab/google-ads-transparency-competitor-ads)

License: MIT
