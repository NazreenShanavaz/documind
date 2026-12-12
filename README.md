# DocuMind

Question answering and summaries for PDFs, with the retrieved pages shown. Runs fully locally.

![DocuMind screenshot](screenshot.png)

## Stack
Python, LangChain, ChromaDB, Hugging Face embeddings (all-MiniLM-L6-v2), Ollama with Qwen 2.5 (1.5b), FastAPI, Streamlit.

## Run
1. Install [Ollama](https://ollama.com), then: `ollama pull qwen2.5:1.5b`
2. `python -m venv .venv` and activate it (Windows: `.venv\Scripts\activate`, else `source .venv/bin/activate`)
3. `pip install -r requirements.txt`
4. Terminal 1: `python -m uvicorn api:app --port 8000`
5. Terminal 2: `streamlit run ui.py`
6. Upload `sample_handbook.pdf` to try it.

## How it works
1. The PDF text is extracted page by page and split into chunks.
2. Each chunk is embedded and stored in ChromaDB with its page number.
3. A question (plus the previous one, for follow-ups) retrieves the 4 most similar chunks.
4. Qwen answers using only those chunks, or says it couldn't find the answer.

## Design choices
- Chunks of 800 characters with 120 overlap, split per page so each chunk keeps its page number. The overlap stops facts being cut at chunk boundaries.
- all-MiniLM-L6-v2 embeddings: small and fast on a CPU.
- Top 4 chunks are retrieved, and the prompt restricts the model to them.
- For follow-ups, the previous question is added to the search and recent conversation is given to the model. An earlier version that rewrote follow-ups into standalone questions failed with the 1.5b model, so I replaced it.

## Tests
Run on `sample_handbook.pdf` (5 pages) with `qwen2.5:1.5b`.

| Test | Expected | Result |
|---|---|---|
| Annual leave days | 30 days, page 3 | Pass |
| Follow-up: how many can be carried over? | 10 | Pass |
| Question not in document (dress code) | "I couldn't find that" | Pass |
| Summary | Covers all five sections | Pass (omits the Sunday to Thursday working week) |

## Limitations
- Tested only on one short sample document, so retrieval quality on long documents is unmeasured.
- The source boxes show all retrieved passages, not proof that every claim is supported.
- No OCR, so scanned PDFs are rejected.
- The index is in memory and lost when the API restarts.
- Long documents are summarised from sampled sections.
- A small model can make mistakes; a larger Qwen model would likely improve answers.