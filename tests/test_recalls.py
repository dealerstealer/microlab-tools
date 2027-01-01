"""Recall tools in every framework. Rows are shortened copies of live runs of 01.01.2027."""
import asyncio
import json
from unittest import mock

import pytest

import microlab_tools.client as c
from microlab_tools._functions import build_functions

STROLLER = {"valid": True, "source": "CPSC", "recallId": "20755", "date": "2020-07-02", "reportDate": None,
            "product": "Belecoo 535-S Baby Strollers", "hazard": "h" * 900, "remedy": "Refund", "models": [],
            "classification": None, "description": "d", "retailers": ["Amazon"], "error": None}
FORD = {"valid": True, "nhtsaId": "26V843000", "reportReceivedDate": "2026-12-23", "manufacturer": "Ford Motor Company",
        "subject": "Windshield Wipers May Fail", "potentiallyAffected": 20038, "doNotDrive": False,
        "correctiveAction": "c" * 900, "error": None}
BAD = {"valid": False, "matchedInput": "upc: 12", "error": "UPC must have 6-14 digits", "product": None}


@pytest.fixture
def http():
    calls = []

    def fake(req, timeout):
        calls.append((req.full_url, json.loads(req.data)))
        r = mock.MagicMock()
        rows = [FORD] if "nhtsa-recall-feed" in req.full_url else [STROLLER]
        r.__enter__.return_value.read.return_value = json.dumps(rows).encode()
        return r
    with mock.patch("urllib.request.urlopen", fake):
        yield calls


def client(**k): return c.MicroLabClient(token="T", **k)


def test_payloads(http):
    f = build_functions(client(max_charge_usd=0.05))
    r = f["search_product_recalls"](["Belecoo stroller"], sources=["cpsc"], date_from="2020-01-01")["results"][0]
    assert http[0][1] == {"queries": ["Belecoo stroller"], "sources": ["cpsc"], "dateFrom": "2020-01-01",
                          "maxResults": 10, "maxResultsPerSearch": 10}
    assert "product-recalls-search" in http[0][0] and http[0][0].endswith("&maxTotalChargeUsd=0.05")
    assert len(r["hazard"]) == 503 and not {"retailers", "models", "classification", "error"} & set(r)
    r = f["list_vehicle_recalls"](["Ford"], since="2026-12-01", max_results=1)
    assert http[1][1] == {"manufacturers": ["Ford"], "since": "2026-12-01", "doNotDriveOnly": False,
                          "onlyNew": False, "includeText": True, "maxItems": 1}
    assert r["results"][0]["doNotDrive"] is False and "limit of 1" in r["note"]
    f["list_vehicle_recalls"](max_results=5000)
    assert http[2][1]["maxItems"] == 100
    client().validate_emails("a@b.com")
    assert "maxTotalChargeUsd" not in http[3][0]


def test_empty_search_is_an_error_and_sends_nothing(http):
    assert "UPC" in build_functions(client())["search_product_recalls"]()["error"] and http == []


def test_bad_input_row_stays_and_is_not_counted():
    with mock.patch.object(c.MicroLabClient, "run", lambda *a: [BAD]):
        r = build_functions(client())["search_product_recalls"](upcs=["12"], max_results=1)
    assert r == {"results": [{"valid": False, "matchedInput": "upc: 12", "error": "UPC must have 6-14 digits"}]}


def test_dangerous_recalls_come_first():
    items = [{"campaign": f"N{i}", "date": f"2020-01-{i + 1:02d}"} for i in range(12)]
    items.append({"campaign": "OLD", "date": "2001-01-01", "parkIt": True})
    with mock.patch.object(c.MicroLabClient, "run", lambda *a: [{"recalls": {"items": items}}]):
        r = build_functions(client())["decode_vin"](["x"])["results"][0]["recalls"]["items"]
    assert [x["campaign"] for x in r[:2]] == ["OLD", "N11"]


PRODUCT, CAR = {"queries": ["Belecoo stroller"]}, {"manufacturers": ["Ford"], "max_results": 1}


def check(a, b):
    a, b = (json.loads(x) if isinstance(x, str) else x for x in (a, b))
    assert a["results"][0]["recallId"] == "20755" and b["results"][0]["nhtsaId"] == "26V843000"


def test_langchain(http):
    pytest.importorskip("langchain_core")
    from microlab_tools.langchain import get_tools
    t = {x.name: x for x in get_tools(client())}
    check(t["search_product_recalls"].invoke(PRODUCT), t["list_vehicle_recalls"].invoke(CAR))


def test_llama_index(http):
    pytest.importorskip("llama_index.core")
    from microlab_tools.llama_index import get_tools
    t = {x.metadata.name: x for x in get_tools(client())}
    check(t["search_product_recalls"].call(**PRODUCT).raw_output, t["list_vehicle_recalls"].call(**CAR).raw_output)


def test_smolagents(http):
    pytest.importorskip("smolagents")
    from microlab_tools.smolagents import ListVehicleRecallsTool, SearchProductRecallsTool
    check(SearchProductRecallsTool(client())(**PRODUCT), ListVehicleRecallsTool(client())(**CAR))


def test_crewai(http):
    pytest.importorskip("crewai")
    from microlab_tools.crewai import ListVehicleRecallsTool, SearchProductRecallsTool
    with mock.patch.dict("os.environ", {"APIFY_API_TOKEN": "T"}):
        check(SearchProductRecallsTool().run(**PRODUCT), ListVehicleRecallsTool().run(**CAR))


def test_openai_agents(http):
    pytest.importorskip("agents")
    from agents.tool_context import ToolContext
    from microlab_tools.openai_agents import get_tools
    t = {x.name: x for x in get_tools(client())}

    def call(name, args):
        ctx = ToolContext(context=None, tool_name=name, tool_call_id="1", tool_arguments=json.dumps(args))
        return asyncio.run(t[name].on_invoke_tool(ctx, json.dumps(args)))
    # strict mode: the model sends every field, unused ones as null or ""
    full = {**PRODUCT, "upcs": None, "models": None, "sources": None, "date_from": "", "max_results": 10}
    check(call("search_product_recalls", full), call("list_vehicle_recalls", CAR))


def test_google_adk(http):
    pytest.importorskip("google.adk")
    from microlab_tools.google_adk import MicroLabToolset
    t = {x.name: x for x in asyncio.run(MicroLabToolset(client()).get_tools())}
    ctx = mock.MagicMock()
    check(asyncio.run(t["search_product_recalls"].run_async(args=PRODUCT, tool_context=ctx)),
          asyncio.run(t["list_vehicle_recalls"].run_async(args=CAR, tool_context=ctx)))


def test_pydantic_ai(http):
    pytest.importorskip("pydantic_ai")
    from pydantic_ai import Agent
    from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
    from pydantic_ai.models.function import FunctionModel
    from microlab_tools.pydantic_ai import get_toolset
    seen = []

    def model(messages, info):
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart("search_product_recalls", PRODUCT),
                                        ToolCallPart("list_vehicle_recalls", CAR)])
        seen.extend(p.content for p in messages[-1].parts)
        return ModelResponse(parts=[TextPart("done")])
    Agent(FunctionModel(model), toolsets=[get_toolset(client())]).run_sync("x")
    check(*seen)


def test_agno(http):
    """Agno's own loop: a real OpenAI model class, only its HTTP answers are scripted."""
    pytest.importorskip("agno")
    pytest.importorskip("openai")
    import httpx
    from agno.agent import Agent
    from agno.models.openai import OpenAIChat
    from microlab_tools.agno import MicroLabTools
    sent = []

    def answer(request):
        body = json.loads(request.content)
        sent.append(body)
        if len(sent) == 1:
            calls = [("1", "search_product_recalls", PRODUCT), ("2", "list_vehicle_recalls", CAR)]
            msg = {"role": "assistant", "content": None, "tool_calls": [
                {"id": i, "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, n, a in calls]}
        else:
            msg = {"role": "assistant", "content": "done"}
        return httpx.Response(200, json={"id": "x", "object": "chat.completion", "created": 1, "model": "m", "choices": [
            {"index": 0, "finish_reason": "stop", "message": msg}]})
    llm = OpenAIChat(id="m", api_key="k", http_client=httpx.Client(transport=httpx.MockTransport(answer)))
    names = ["search_product_recalls", "list_vehicle_recalls"]
    out = Agent(model=llm, tools=[MicroLabTools(client(), include_tools=names)], telemetry=False).run("x")
    assert out.content == "done"
    tools = {t["function"]["name"]: t["function"] for t in sent[0]["tools"]}
    assert set(tools) == set(names) and "recalls" in tools["search_product_recalls"]["description"]
    props = tools["search_product_recalls"]["parameters"]["properties"]
    assert props["queries"]["type"] == "array" and "brands" in props["queries"]["description"]
    assert not tools["search_product_recalls"]["parameters"].get("required")
    check(*[m["content"] for m in sent[1]["messages"] if m["role"] == "tool"])
    assert len(MicroLabTools(client()).functions) == 7
