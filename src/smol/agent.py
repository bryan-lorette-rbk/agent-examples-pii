from smolagents import LiteLLMModel
from smolagents import Agent, tool
import os
from dotenv import load_dotenv  

load_dotenv()


model = LiteLLMModel(
    id="claude-sonnet-4-5",
    api_base=os.getenv("LLM_BASE_URL"),
    api_key=os.getenv("LLM_API_KEY"),
    top_p=None
)  
