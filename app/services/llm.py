import logging
from functools import lru_cache

from groq import BadRequestError
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_groq import ChatGroq

from app.config import settings

logger = logging.getLogger(__name__)

NO_TOOLS = ("\n\nReply in plain text only. Never call tools or functions and never output JSON. "
            "If the user asks for an action such as a refund, describe its status in words; "
            "the system performs actions separately.")


@lru_cache(maxsize=1)
def chat_model():
    return ChatGroq(api_key=settings.GROQ_API_KEY, model=settings.GROQ_MODEL, temperature=0)


def _to_text(output):
    if isinstance(output, str):
        return output
    if isinstance(output, list):
        return ' '.join(x.get('text', '') for x in output if isinstance(x, dict)).strip()
    return str(output)


def respond(system, question, fallback="I've noted your request and it is being processed."):
    try:
        output = chat_model().invoke([
            SystemMessage(content=system + NO_TOOLS),
            HumanMessage(content=question),
        ]).content
        return _to_text(output)
    except BadRequestError as e:
        if 'tool_use_failed' in str(e):
            logger.warning('Model attempted a tool call; using fallback text')
            return fallback
        raise