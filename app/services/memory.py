"""Pinecone policy retrieval and thread-isolated semantic memory. No offline fallback."""
import hashlib, json, time
from functools import lru_cache
from app.config import settings
from langsmith import traceable

DIM = 1024

@lru_cache(maxsize=1)
def client():
    from pinecone import Pinecone
    if not settings.PINECONE_API_KEY:
        raise RuntimeError('PINECONE_API_KEY is required')
    return Pinecone(api_key=settings.PINECONE_API_KEY)

def ensure_index():
    from pinecone import ServerlessSpec
    pc = client()
    if settings.PINECONE_INDEX not in pc.list_indexes().names():
        pc.create_index(name=settings.PINECONE_INDEX, dimension=DIM, metric='cosine',
                        spec=ServerlessSpec(cloud=settings.PINECONE_CLOUD, region=settings.PINECONE_REGION))
    for _ in range(60):
        info = pc.describe_index(settings.PINECONE_INDEX)
        if info.dimension != DIM:
            raise RuntimeError(f'Pinecone index has dimension {info.dimension}; expected {DIM}')
        if info.status.get('ready'):
            return pc.Index(settings.PINECONE_INDEX)
        time.sleep(2)
    raise RuntimeError('Pinecone index not ready within 120 seconds')

@lru_cache(maxsize=1)
def index():
    return ensure_index()


import hashlib, math, time
from functools import lru_cache
from app.config import settings
DIM = 1024

@lru_cache(maxsize=1)
def _embedding_model():
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    if not settings.GEMINI_API_KEY:
        raise RuntimeError('GEMINI_API_KEY is required')
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-2-preview",
        google_api_key=settings.GEMINI_API_KEY,
        output_dimensionality=DIM,
    )

def embedding(text, is_query=False):
    model = _embedding_model()
    vector = model.embed_query(text) if is_query else model.embed_documents([text])[0]
    # Reduced-dimension Gemini vectors are not pre-normalized
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    vector = [x / norm for x in vector]
    if len(vector) != DIM:
        raise RuntimeError(f'Embedding dimension mismatch: got {len(vector)}, expected {DIM}')
    return vector

# def embedding(text):
#     from app.services.aws_client import bedrock_runtime_client
#     body = json.dumps({'inputText': text, 'dimensions': DIM, 'normalize': True})
#     r = bedrock_runtime_client().invoke_model(modelId=settings.BEDROCK_EMBED_MODEL, body=body,
#                                                contentType='application/json', accept='application/json')
#     vector = json.loads(r['body'].read())['embedding']
#     if len(vector) != DIM:
#         raise RuntimeError('Embedding dimension mismatch')
#     return vector

def seed_policies(docs):
    idx = index()
    for doc in docs:
        content = f"{doc['title']}\n{doc['body']}"
        idx.upsert(vectors=[{'id': str(doc['id']), 'values': embedding(content),
                             'metadata': {'text': content, 'title': doc['title']}}], namespace='company-policy')
    return {'indexed': len(docs), 'namespace': 'company-policy'}

# def search_policies(question, top_k=4):
#     result = index().query(vector=embedding(question), top_k=top_k, include_metadata=True,
#                            namespace='company-policy')
#     return [m.metadata['text'] for m in result.matches if m.metadata and m.metadata.get('text')]

def search_policies(question, top_k=4):
    result = index().query(vector=embedding(question, is_query=True), top_k=top_k,
                           include_metadata=True, namespace='company-policy')
    return [m.metadata['text'] for m in result.matches if m.metadata and m.metadata.get('text')]

@traceable
def upsert_fact(thread_id, key, value):
    """Stable vector ID overwrites old preference when updated; scoped by thread."""
    text = f'{key}: {value}'
    vector_id = hashlib.sha256(f'{thread_id}:{key}'.encode()).hexdigest()
    index().upsert(vectors=[{'id': vector_id, 'values': embedding(text),
                             'metadata': {'text': text, 'thread_id': thread_id, 'key': key}}],
                   namespace='customer-memory')


def search_memories(thread_id, question, top_k=5):
    result = index().query(vector=embedding(question, is_query=True), top_k=top_k,
                           include_metadata=True, namespace='customer-memory',
                           filter={'thread_id': {'$eq': thread_id}})
    return [m.metadata['text'] for m in result.matches if m.metadata and m.metadata.get('text')]

# def search_memories(thread_id, question, top_k=5):
#     result = index().query(vector=embedding(question), top_k=top_k, include_metadata=True,
#                            namespace='customer-memory', filter={'thread_id': {'$eq': thread_id}})
#     return [m.metadata['text'] for m in result.matches if m.metadata and m.metadata.get('text')]