"""Competitor ad briefing. pip install "microlab-tools[openai-agents]" """
from agents import Agent, Runner
from microlab_tools.openai_agents import get_tools

tools = [t for t in get_tools() if t.name in ("competitor_google_ads", "web_page_to_markdown")]
agent = Agent(name="Ad analyst", tools=tools, instructions=(
    "List the competitor's Google ads, longest running first, and sum up the offers. "
    "If coverage says the list was not read to the end, say how many ads you saw and Google's estimate."))
print(Runner.run_sync(agent, "What does freshbooks.com advertise on Google in the US?").final_output)
