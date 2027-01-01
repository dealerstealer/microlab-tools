"""Used-car research agent. pip install "microlab-tools[google-adk]"; run with `adk run` or `adk web`."""
from google.adk.agents import Agent
from microlab_tools.google_adk import MicroLabToolset

root_agent = Agent(
    model="gemini-flash-latest",
    name="used_car_agent",
    instruction=("Decode the VIN, then list the recalls and the most common complaints for that model. "
                 "Say that open recalls on the exact car must be checked at nhtsa.gov/recalls."),
    tools=[MicroLabToolset(tool_filter=["decode_vin", "web_page_to_markdown"])],
)
