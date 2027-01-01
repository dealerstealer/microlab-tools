"""Pydantic AI toolset. Requires `pip install microlab-tools[pydantic-ai]`.

    from pydantic_ai import Agent
    from microlab_tools.pydantic_ai import get_toolset
    agent = Agent("openai:gpt-5-mini", toolsets=[get_toolset()])
"""
from __future__ import annotations

from typing import Optional

from pydantic_ai.toolsets import FunctionToolset

from ._functions import build_functions
from .client import MicroLabClient


def get_toolset(client: Optional[MicroLabClient] = None) -> FunctionToolset:
    return FunctionToolset(tools=list(build_functions(client or MicroLabClient()).values()))
