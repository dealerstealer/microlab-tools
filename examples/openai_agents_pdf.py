"""pip install "microlab-tools[openai-agents]" """
from agents import Agent, Runner
from microlab_tools.openai_agents import get_tools

agent = Agent(name="Paper reader", instructions="Read the PDF before answering.", tools=get_tools())
print(Runner.run_sync(agent, "Give 5 key points of https://arxiv.org/abs/1706.03762").final_output)
