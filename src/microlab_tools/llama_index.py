"""LlamaIndex tools. Requires `pip install microlab-tools[llama-index]`.

    from microlab_tools.llama_index import get_tools
    agent = FunctionAgent(tools=get_tools(), llm=llm)
"""
from __future__ import annotations

from typing import List, Optional

from llama_index.core.tools import FunctionTool

from ._functions import build_functions
from ._specs import SPECS
from .client import MicroLabClient


def get_tools(client: Optional[MicroLabClient] = None) -> List[FunctionTool]:
    c = client or MicroLabClient()
    fns = {name: getattr(c, name) for name in SPECS}
    for name in ("search_product_recalls", "list_vehicle_recalls", "decode_vin", "competitor_google_ads"):  # trimmed output: the raw rows are long
        fns[name] = build_functions(c)[name]
    return [
        FunctionTool.from_defaults(fn=fns[name], name=name, description=spec["description"])
        for name, spec in SPECS.items()
    ]
