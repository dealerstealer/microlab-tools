"""Agno toolkit. Requires `pip install microlab-tools[agno]`.

    from agno.agent import Agent
    from microlab_tools.agno import MicroLabTools
    agent = Agent(model=..., tools=[MicroLabTools(include_tools=["search_product_recalls"])])
"""
from __future__ import annotations

import functools
import json
from typing import Any, Optional

from agno.tools import Toolkit

from ._functions import build_functions
from .client import MicroLabClient


def _as_json(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        return json.dumps(fn(*args, **kwargs), ensure_ascii=False)
    wrapper.__annotations__ = {**fn.__annotations__, "return": str}
    return wrapper


class MicroLabTools(Toolkit):
    """All Micro-API Lab tools. Toolkit options such as `include_tools` and `cache_results` work as usual."""

    def __init__(self, client: Optional[MicroLabClient] = None, **kwargs: Any):
        functions = build_functions(client or MicroLabClient()).values()
        super().__init__(name="microlab_tools", tools=[_as_json(f) for f in functions], **kwargs)
