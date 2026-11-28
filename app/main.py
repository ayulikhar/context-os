from uuid import uuid4

from fastapi import FastAPI, HTTPException, status

from app.schemas import ConversationCreate, ConversationRecord


app = FastAPI(
    title="ContextOS API",
    description="A unified AI memory and context engine",
    version="0.1.0"
)


# Temporary in-memory storage
conversations: dict[str, ConversationRecord] = {}


@app.get("/")
def root():
    return {
        "message": "Welcome to ContextOS",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "ContextOS API"
    }


@app.post(
    "/conversations",
    response_model=ConversationRecord,
    status_code=status.HTTP_201_CREATED
)
def create_conversation(data: ConversationCreate):

    conversation = ConversationRecord(
        id=str(uuid4()),
        **data.model_dump()
    )

    conversations[conversation.id] = conversation

    return conversation


@app.get("/conversations")
def get_conversations():
    return list(conversations.values())


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):

    conversation = conversations.get(conversation_id)

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return conversation


@app.get("/sources")
def get_sources():

    sources = {}

    for conversation in conversations.values():
        sources[conversation.source] = (
            sources.get(conversation.source, 0) + 1
        )

    return sources