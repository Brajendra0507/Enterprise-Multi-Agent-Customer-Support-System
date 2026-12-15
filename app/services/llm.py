from functools import lru_cache
# from langchain_aws import ChatBedrock
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_nvidia_ai_endpoints import llm
from app.config import settings
from app.services.aws_client import bedrock_runtime_client

from langchain_groq import ChatGroq



@lru_cache(maxsize=1)
def chat_model():
    return ChatGroq(api_key = settings.GROQ_API_KEY, model=settings.GROQ_MODEL, temperature=0.7)

def respond(system, question):
    output = chat_model().invoke([SystemMessage(content=system), HumanMessage(content=question)]).content
    if isinstance(output, str):
        return output
    if isinstance(output, list):
        return ' '.join(x.get('text', '') for x in output if isinstance(x, dict)).strip()
    return str(output)