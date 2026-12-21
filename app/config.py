import os
from dotenv import load_dotenv

load_dotenv()

class settings:
    PINECONE_API_KEY=os.getenv("PINECONE_API_KEY")
    PINECONE_INDEX='enterprise-rag'
    PINECONE_CLOUD='aws'
    PINECONE_REGION='us-east-1'

    DATABASE_URL=os.getenv("DATABASE_URL")

    AWS_ACCESS_KEY_ID=os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY=os.getenv("AWS_SECRET_ACCESS_KEY")
    AWS_REGION=os.getenv("AWS_REGION")
    AWS_SESSION_TOKEN= os.getenv("AWS_SESSION_TOKEN")
    # BEDROCK_CHAT_MODEL='amazon.nova-lite-v1:0'
    BEDROCK_CHAT_MODEL='amazon.nova-micro-v1:0'
    BEDROCK_EMBED_MODEL='amazon.titan-embed-text-v2:0'
    ENABLE_NEMO = True

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = "openai/gpt-oss-20b"
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
    QDRANT_CLUSTER_ENDPOINT = os.getenv("QDRANT_CLUSTER_ENDPOINT")
    QDRANT_COLLECTION = "RAG_Project_1"

    LANGSMITH_API_KEY= os.getenv("LANGSMITH_API_KEY")
    LANGSMITH_PROJECT_NAME = os.getenv("LANGSMITH_PROJECT_NAME")


settings = settings()