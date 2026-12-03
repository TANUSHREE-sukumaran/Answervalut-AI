
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.app.ingestion.pdf_loader import extract_text_from_pdf
from backend.app.ingestion.text_processor import clean_text, create_chunks
from backend.app.ingestion.embedding import (
    load_embedding_model,
    generate_embeddings
)
from backend.app.retrieval.vector_store import store_embeddings
from backend.app.graph.rag_graph import stream_rag_response
from backend.app.memory.chat_history import (
    save_message,
    save_chat,
    get_all_chats,
    get_chat_history
)


# Initialize FastAPI.
app = FastAPI(
    title="PDF RAG Chatbot API",
    description="API for document-based question answering",
    version="1.0.0"
)


# Request model.
class QuestionRequest(BaseModel):
    question: str
    document_id: str
    thread_id: str = Form(...)


# Load embedding model once.
embedding_model = load_embedding_model()


# Configure CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Directory for uploaded PDFs.
UPLOAD_DIR = Path("data/documents")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/")
def home():
    return {
        "message": "PDF RAG Chatbot API is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }



@app.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    thread_id: str = Form(...)
):
    """Upload, process, embed, and store a PDF."""

    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    if not thread_id:
        raise HTTPException(
            status_code=400,
            detail="Thread ID is required."
        )

    unique_filename = f"{uuid4().hex}.pdf"
    file_path = UPLOAD_DIR / unique_filename

    try:
        content = await file.read()

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is not a valid PDF."
            )

        file_path.write_bytes(content)

    finally:
        await file.close()

    try:
        pages = extract_text_from_pdf(file_path)

        cleaned_pages = [
            {
                **page,
                "text": clean_text(page["text"])
            }
            for page in pages
        ]

        chunks = create_chunks(cleaned_pages)

        if not chunks:
            raise ValueError("No text chunks were created from the PDF.")

        document_id = unique_filename

        for chunk in chunks:
            chunk["document_id"] = document_id

        embedded_chunks = generate_embeddings(
            chunks,
            embedding_model
        )

        collection = store_embeddings(
            embedded_chunks,
            document_id=document_id
        )

        # Save chat details.
        save_chat(
            thread_id=thread_id,
            document_id=document_id,
            filename=file.filename
        )

        return {
            "message": "PDF uploaded and processed successfully!",
            "thread_id": thread_id,
            "filename": file.filename,
            "saved_as": unique_filename,
            "document_id": document_id,
            "pages_extracted": len(pages),
            "total_chunks": len(chunks),
            "first_chunk": chunks[0]["text"],
            "total_embeddings": len(embedded_chunks),
            "embedding_dimensions": len(
                embedded_chunks[0]["embedding"]
            ),
            "stored_in_chromadb": True,
            "chromadb_collection": collection.name,
            "chromadb_total_records": collection.count()
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@app.post("/ask")
def ask_question(request: QuestionRequest):
    """Answer a question using the selected PDF."""

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        # Save user question.
        save_message(
            request.thread_id,
            "user",
            request.question
        )

        # Execute RAG workflow.
        events = list(
            stream_rag_response(
                query=request.question,
                thread_id=request.thread_id,
                document_id=request.document_id
            )
        )

        # Extract generated answer.
        answer = ""

        for event in events:
            if "generate" in event:
                answer = event["generate"]["answer"]

        if not answer:
            raise RuntimeError("No answer was generated.")

        # Save assistant response.
        save_message(
            request.thread_id,
            "assistant",
            answer
        )

        return {
            "thread_id": request.thread_id,
            "document_id": request.document_id,
            "question": request.question,
            "answer": answer
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

@app.get("/chats")
def get_chats():
    """Get all saved chats."""
    return {
        "chats": get_all_chats()
    }


@app.get("/chats/{thread_id}/messages")
def get_chat_messages(thread_id: str):
    """Get messages from a selected conversation."""

    messages = get_chat_history(thread_id)

    return {
        "thread_id": thread_id,
        "messages": messages
    }
