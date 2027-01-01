"""Research agent that reads web pages and PDFs. pip install "microlab-tools[langchain]" langchain langchain-openai"""
from langchain.agents import create_agent
from microlab_tools.langchain import get_tools

agent = create_agent("openai:gpt-5-mini", get_tools())
out = agent.invoke({"messages": [("user", "Summarize https://en.wikipedia.org/wiki/Retrieval-augmented_generation in 5 bullets")]})
print(out["messages"][-1].content)
