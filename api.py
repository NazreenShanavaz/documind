
import io
import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import ChatOllama
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel, Field
from pypdf import PdfReader

app = FastAPI(title="DocuMind")

# Embedding model
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

# Local LLM - Qwen 2.5 1.5B
llm = ChatOllama(
    model="qwen2.5:1.5b",
    temperature=0,
    num_ctx=4096
)

# Text splitter
splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=120
)

# In-memory document storage
docs = {}  # doc_id -> {"store", "chunks"}

NOT_FOUND = "I couldn't find that in the document."


class Question(BaseModel):
    doc_id: str
    question: str
    history: list[dict] = Field(default_factory=list)


def get_doc(doc_id):
    if doc_id not in docs:
        raise HTTPException(
            status_code=404,
            detail="Document not found. Upload it again."
        )
    return docs[doc_id]


def ask_llm(prompt):
    try:
        return llm.invoke(prompt).content.strip()
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Model request failed. Is Ollama running? {e}"
        )


@app.post("/upload")
def upload(file: UploadFile = File(...)):
    try:
        pages = PdfReader(io.BytesIO(file.file.read())).pages

        texts = []
        metas = []

        for number, page in enumerate(pages, 1):
            page_text = page.extract_text() or ""

            for chunk in splitter.split_text(page_text):
                texts.append(chunk)
                metas.append({"page": number})

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not read this PDF."
        )

    if not texts:
        raise HTTPException(
            status_code=400,
            detail="No text found. Scanned PDFs need OCR."
        )

    doc_id = uuid.uuid4().hex

    store = Chroma.from_texts(
        texts,
        embeddings,
        metadatas=metas,
        collection_name=f"doc_{doc_id}"
    )

    docs[doc_id] = {
        "store": store,
        "chunks": list(zip(texts, metas))
    }

    return {
        "doc_id": doc_id,
        "pages": len(pages),
        "chunks": len(texts)
    }


@app.post("/ask")
def ask(q: Question):
    if "summar" in q.question.lower() and len(q.question.split()) <= 5:
        return {"answer": summary(q.doc_id)["summary"], "sources": []}
    store = get_doc(q.doc_id)["store"]
    previous = [m["content"] for m in q.history if m["role"] == "user"][-1:]
    hits = store.similarity_search(" ".join(previous + [q.question]), k=4)
    context = "\n\n".join(f"[Page {h.metadata['page']}] {h.page_content}" for h in hits)
    history = "\n".join(f"{m['role']}: {m['content'][:300]}" for m in q.history[-4:])
    answer = ask_llm(
        "Answer the question using only the context. Use the conversation only "
        "to understand words like 'it' or 'those'. "
        f"If the context does not contain the answer, reply exactly: {NOT_FOUND}\n\n"
        f"Context:\n{context}\n\nConversation:\n{history}\n\nQuestion: {q.question}")
    sources = [] if NOT_FOUND in answer else [
        {"page": h.metadata["page"], "text": h.page_content} for h in hits]
    return {"answer": answer, "sources": sources}
def summary(doc_id: str):
    chunks = get_doc(doc_id)["chunks"]

    step = max(1, -(-len(chunks) // 12))

    text = "\n\n".join(
        t for t, _ in chunks[::step]
    )

    note = " (based on sampled sections)" if step > 1 else ""

    result = ask_llm(
        f"Summarise in 5 short bullet points:\n\n{text}"
    )

    return {
        "summary": result + note
    }
