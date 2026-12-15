from app.db import init

from app.services.llm import respond

from app.config import settings

output = respond("You are a helpful assistant.", "What is the capital of France?")

print("Response: ", output)

# from app.config import settings

# print("AWS_REGION =", settings.AWS_REGION)
# print("MODEL =", settings.BEDROCK_CHAT_MODEL)
