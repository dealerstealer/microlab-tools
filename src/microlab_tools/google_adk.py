"""Google ADK toolset. Requires `pip install microlab-tools[google-adk]`.

    from google.adk.agents import Agent
    from microlab_tools.google_adk import MicroLabToolset
    root_agent = Agent(model="gemini-flash-latest", name="reader", tools=[MicroLabToolset()])
"""
from __future__ import annotations

import asyncio
import functools
from typing import List, Optional, Union

from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.base_toolset import BaseToolset, ToolPredicate
from google.adk.tools.function_tool import FunctionTool

from ._functions import build_functions
from .client import MicroLabClient


def _async(fn):
    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):  # HTTP call runs in a thread, so the event loop stays free
        return await asyncio.to_thread(fn, *args, **kwargs)
    return wrapper


class MicroLabToolset(BaseToolset):
    """All Micro-API Lab tools; pass `tool_filter=["decode_vin"]` to expose only some of them."""

    def __init__(self, client: Optional[MicroLabClient] = None, *,
                 tool_filter: Optional[Union[ToolPredicate, List[str]]] = None,
                 tool_name_prefix: Optional[str] = None):
        super().__init__(tool_filter=tool_filter, tool_name_prefix=tool_name_prefix)
        self._tools = [FunctionTool(_async(f)) for f in build_functions(client or MicroLabClient()).values()]

    async def get_tools(self, readonly_context: Optional[ReadonlyContext] = None) -> List[BaseTool]:
        return [t for t in self._tools if self._is_tool_selected(t, readonly_context)]

    async def close(self) -> None:
        pass
