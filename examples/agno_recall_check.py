"""Ask an Agno agent about a recall. Needs APIFY_API_TOKEN and OPENAI_API_KEY.

pip install "microlab-tools[agno]" openai
"""
from agno.agent import Agent
from agno.models.openai import OpenAIResponses

from microlab_tools import MicroLabClient
from microlab_tools.agno import MicroLabTools

agent = Agent(
    model=OpenAIResponses(id="gpt-5-mini"),
    tools=[MicroLabTools(MicroLabClient(max_charge_usd=0.05), include_tools=["search_product_recalls"])],
    instructions="Give the recall date, hazard, remedy and link. If nothing is found, say that this is not proof of safety.",
)
agent.print_response("Has the Belecoo 535-S stroller been recalled in the US?")
