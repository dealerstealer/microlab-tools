"""Run each framework's own agent loop with a scripted model and a fake HTTP layer."""
import asyncio
import json
from unittest import mock

import pytest

import microlab_tools.client as c
from microlab_tools._functions import build_functions

NAMES = {"web_page_to_markdown", "pdf_to_text", "validate_emails", "search_product_recalls",
         "list_vehicle_recalls", "decode_vin", "competitor_google_ads"}
VIN = "1HGCM82633A004352"
VIN_ROW = {"vin": VIN, "valid": True, "vehicle": {"make": "HONDA", "model": "Accord"},
           "recalls": {"found": True, "count": 12, "items": [
               {"campaign": f"C{i:02d}", "date": f"20{i:02d}-01-01", "component": "AIR BAGS",
                "summary": "long " * 200, "consequence": "x", "remedy": "y", "parkIt": False, "parkOutside": False}
               for i in range(12)]},
           "note": "Recalls are for the make/model/year (not confirmed open on this exact VIN)."}


class _Resp:
    def __init__(self, data): self._d = json.dumps(data).encode()
    def read(self): return self._d
    def __enter__(self): return self
    def __exit__(self, *a): return False


@pytest.fixture
def http():
    calls = []

    def fake(req, timeout):
        calls.append((req.full_url, json.loads(req.data)))
        return _Resp([VIN_ROW] if "vin-report" in req.full_url else [{"ok": True}])
    with mock.patch("urllib.request.urlopen", fake):
        yield calls


def client(): return c.MicroLabClient(token="T")


def test_functions(http):
    f = build_functions(client())
    assert set(f) == NAMES
    r = f["decode_vin"](["1hgcm82633a004352"])["results"][0]["recalls"]
    assert http[0][1] == {"vins": [VIN], "includeComplaints": False}
    assert r["count"] == 12 and r["itemsShown"] == 10 and r["itemsOmitted"] == 2
    assert r["items"][0]["campaign"] == "C11" and "summary" not in r["items"][0]
    f["web_page_to_markdown"](["https://x"])
    f["pdf_to_text"](["https://x/a.pdf"], max_chars=0)
    assert http[1][1]["maxCharsPerPage"] == 20000 and "maxCharsPerPdf" not in http[2][1]


def test_error_is_returned_not_raised(monkeypatch):
    def boom(req, timeout): raise TimeoutError("timed out")
    with mock.patch("urllib.request.urlopen", boom):
        assert "timed out" in build_functions(client())["validate_emails"](["a@b.com"])["error"]


def test_google_adk(http):
    pytest.importorskip("google.adk")
    from google.adk.agents import Agent
    from google.adk.models import BaseLlm, LlmResponse
    from google.adk.runners import InMemoryRunner
    from google.genai import types
    from microlab_tools.google_adk import MicroLabToolset
    seen = {}

    class Fake(BaseLlm):
        async def generate_content_async(self, llm_request, stream=False):
            last = llm_request.contents[-1].parts[0]
            if last.function_response:
                seen["resp"] = last.function_response.response
                part = types.Part(text="done")
            else:
                seen["tools"] = set(llm_request.tools_dict)
                seen["decl"] = llm_request.config.tools[0].function_declarations
                part = types.Part(function_call=types.FunctionCall(name="decode_vin", args={"vins": [VIN]}))
            yield LlmResponse(content=types.Content(role="model", parts=[part]))

    async def go():
        agent = Agent(model=Fake(model="fake"), name="car_agent", tools=[MicroLabToolset(client())])
        runner = InMemoryRunner(agent=agent, app_name="t")
        s = await runner.session_service.create_session(app_name="t", user_id="u")
        msg = types.Content(role="user", parts=[types.Part(text="Check " + VIN)])
        async for _ in runner.run_async(user_id="u", session_id=s.id, new_message=msg):
            pass
        return await MicroLabToolset(client(), tool_filter=["decode_vin"]).get_tools()
    only = asyncio.run(go())
    assert seen["tools"] == NAMES and [t.name for t in only] == ["decode_vin"]
    assert seen["resp"]["results"][0]["vehicle"]["make"] == "HONDA"
    pdf = next(d for d in seen["decl"] if d.name == "pdf_to_text")
    schema = pdf.parameters_json_schema or pdf.parameters.model_dump(exclude_none=True)
    assert "pdf_urls" in schema["properties"] and schema["required"] == ["pdf_urls"]


def test_openai_agents(http):
    pytest.importorskip("agents")
    from agents import Agent, ModelResponse, Model, RunConfig, Runner, Usage
    from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText
    from microlab_tools.openai_agents import get_tools
    seen = {}

    class Fake(Model):
        async def get_response(self, system_instructions, input, model_settings, tools, *a, **k):
            seen["tools"] = tools
            if len(input) == 1 or isinstance(input, str):
                out = ResponseFunctionToolCall(call_id="1", name="decode_vin", type="function_call",
                                               arguments=json.dumps({"vins": [VIN]}))
            else:
                seen["out"] = input[-1]["output"]
                out = ResponseOutputMessage(id="m", role="assistant", status="completed", type="message",
                                            content=[ResponseOutputText(text="done", type="output_text", annotations=[])])
            return ModelResponse(output=[out], usage=Usage(), response_id=None)

        def stream_response(self, *a, **k): raise NotImplementedError

    res = Runner.run_sync(Agent(name="a", model=Fake(), tools=get_tools(client())), "Check " + VIN,
                          run_config=RunConfig(tracing_disabled=True))
    assert res.final_output == "done"
    assert {t.name for t in seen["tools"]} == NAMES
    assert json.loads(seen["out"])["results"][0]["vehicle"]["model"] == "Accord"
    web = next(t for t in seen["tools"] if t.name == "web_page_to_markdown")
    assert web.params_json_schema["properties"]["urls"]["description"]


def test_pydantic_ai(http):
    pytest.importorskip("pydantic_ai")
    from pydantic_ai import Agent
    from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
    from pydantic_ai.models.function import FunctionModel
    from microlab_tools.pydantic_ai import get_toolset
    seen = {}

    def model(messages, info):
        seen["tools"] = {t.name: t for t in info.function_tools}
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart("decode_vin", {"vins": [VIN]})])
        seen["ret"] = messages[-1].parts[0].content
        return ModelResponse(parts=[TextPart("done")])
    out = Agent(FunctionModel(model), toolsets=[get_toolset(client())]).run_sync("Check " + VIN)
    assert out.output == "done" and set(seen["tools"]) == NAMES
    assert seen["ret"]["results"][0]["vin"] == VIN
    assert seen["tools"]["decode_vin"].parameters_json_schema["properties"]["vins"]["description"]


def test_smolagents(http):
    pytest.importorskip("smolagents")
    from smolagents import CodeAgent, ToolCallingAgent
    from smolagents.models import (ChatMessage, ChatMessageToolCall, ChatMessageToolCallFunction,
                                   MessageRole, Model)
    from microlab_tools.smolagents import get_tools

    class Code(Model):
        def generate(self, messages, **k):
            return ChatMessage(role=MessageRole.ASSISTANT, content=(
                "<code>\nr = decode_vin(vins=['%s'])\nfinal_answer(r['results'][0]['vehicle']['make'])\n</code>" % VIN))
    assert CodeAgent(tools=get_tools(client()), model=Code(), verbosity_level=0).run("x") == "HONDA"

    class Calls(Model):
        n = 0

        def generate(self, messages, **k):
            self.n += 1
            name, args = (("web_page_to_markdown", {"urls": ["https://x"]}) if self.n == 1
                          else ("final_answer", {"answer": "done"}))
            fn = ChatMessageToolCallFunction(name=name, arguments=args)
            return ChatMessage(role=MessageRole.ASSISTANT, content="",
                               tool_calls=[ChatMessageToolCall(id=str(self.n), type="function", function=fn)])
    agent = ToolCallingAgent(tools=get_tools(client()), model=Calls(), verbosity_level=0)
    assert agent.run("x") == "done"
    assert http[-1][1]["urls"] == ["https://x"] and http[-1][1]["maxCharsPerPage"] == 20000


def test_langchain(http):
    pytest.importorskip("langchain")
    from langchain.agents import create_agent
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import AIMessage
    from microlab_tools.langchain import get_tools

    class Fake(GenericFakeChatModel):
        def bind_tools(self, tools, **k): return self
    m = Fake(messages=iter([AIMessage("", tool_calls=[{"name": "decode_vin", "args": {"vins": VIN}, "id": "1"}]),
                            AIMessage("done")]))
    out = create_agent(m, get_tools(client())).invoke({"messages": [("user", "Check " + VIN)]})["messages"]
    assert out[-1].content == "done" and "HONDA" in out[-2].content
    assert {t.name for t in get_tools(client())} == NAMES


def test_llama_index(http):
    pytest.importorskip("llama_index.core")
    from microlab_tools.llama_index import get_tools
    tools = {t.metadata.name: t for t in get_tools(client())}
    assert set(tools) == NAMES
    assert tools["decode_vin"].call(vins=[VIN]).raw_output["results"][0]["vin"] == VIN


def test_crewai(http):
    pytest.importorskip("crewai")
    from microlab_tools.crewai import DecodeVinTool
    with mock.patch.dict("os.environ", {"APIFY_API_TOKEN": "T"}):
        assert json.loads(DecodeVinTool().run(vins=[VIN]))["results"][0]["vin"] == VIN
