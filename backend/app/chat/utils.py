import os
import openai
from sqlalchemy.orm import Session
from app.chat import models
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain.docstore.document import Document

openai.api_key = os.getenv("OPENAI_API_KEY")

# Initialize OpenAI embeddings
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

# Connection string for pgvector
PGVECTOR_CONN = os.getenv("PGVECTOR_CONN")

# -----------------------
# Normal Chat
# -----------------------
def generate_normal_response(db: Session, user_message: str, user_id: int):
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_message},
        ],
    )

    bot_message = response["choices"][0]["message"]["content"]

    # Store chat
    chat = models.Chat(user_id=user_id, user_message=user_message, bot_message=bot_message, chat_type="normal")
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return bot_message


# -----------------------
# RAG Utils
# -----------------------
def store_document_embeddings(file_text: str, user_id: int):
    """Splits doc into chunks and stores embeddings in pgvector"""
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs = text_splitter.split_text(file_text)

    documents = [Document(page_content=chunk, metadata={"user_id": user_id}) for chunk in docs]

    vector_store = PGVector(
        connection_string=PGVECTOR_CONN,
        embedding_function=embeddings,
        collection_name=f"user_{user_id}_docs"
    )
    vector_store.add_documents(documents)


def retrieve_rag_context(user_id: int, query: str):
    """Retrieve relevant context for a user doc query"""
    vector_store = PGVector(
        connection_string=PGVECTOR_CONN,
        embedding_function=embeddings,
        collection_name=f"user_{user_id}_docs"
    )
    results = vector_store.similarity_search(query, k=3)
    return " ".join([doc.page_content for doc in results])


def generate_rag_response(db: Session, user_id: int, query: str):
    context = retrieve_rag_context(user_id, query)

    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful assistant using user-provided documents."},
            {"role": "user", "content": f"Context: {context}\n\nQuestion: {query}"},
        ],
    )
    bot_message = response["choices"][0]["message"]["content"]

    chat = models.Chat(user_id=user_id, user_message=query, bot_message=bot_message, chat_type="rag")
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return bot_message


# -----------------------
# Topic Chat (Sports, History, Science)
# -----------------------
def generate_topic_response(db: Session, user_id: int, query: str, topic: str):
    """Fetch context from pgvector collection (sports, history, science)"""
    vector_store = PGVector(
        connection_string=PGVECTOR_CONN,
        embedding_function=embeddings,
        collection_name=topic.lower()
    )

    results = vector_store.similarity_search(query, k=3)
    context = " ".join([doc.page_content for doc in results]) if results else ""

    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": f"You are an expert assistant in {topic}."},
            {"role": "user", "content": f"Context: {context}\n\nQuestion: {query}"},
        ],
    )
    bot_message = response["choices"][0]["message"]["content"]

    chat = models.Chat(user_id=user_id, user_message=query, bot_message=bot_message, chat_type=f"topic_{topic}")
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return bot_message
