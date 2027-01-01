"""OpenAI Agents SDK tools. Requires `pip install microlab-tools[openai-agents]`.

    from agents import Agent
    from microlab_tools.openai_agents import get_tools
    agent = Agent(name="Reader", tools=get_tools())
"""
from __future__ import annotations

import asyncio
import functools
import json
from typing import List, Optional

from agents import FunctionTool, function_tool

from ._functions import build_functions
from .client import MicroLabClient


def _as_json(fn):
    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        return json.dumps(await asyncio.to_thread(fn, *args, **kwargs), ensure_ascii=False)
    return wrapper


def get_tools(client: Optional[MicroLabClient] = None) -> List[FunctionTool]:
    return [function_tool(_as_json(f)) for f in build_functions(client or MicroLabClient()).values()]
