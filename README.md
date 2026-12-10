# DocuMind

Question answering and summaries for PDFs, with page sources. Runs locally.

## Run
1. Install Ollama, then: `ollama pull qwen2.5:3b`
2. `python -m venv .venv` and activate it (Windows: `.venv\Scripts\activate`, else `source .venv/bin/activate`)
3. `pip install -r requirements.txt`
4. Terminal 1: `uvicorn api:app --port 8000`
5. Terminal 2: `streamlit run ui.py`

## Design choices
- Chunks of 800 characters with 120 overlap, split per page so each chunk has an exact page number.
- all-MiniLM-L6-v2 embeddings: small and fast on a CPU.
- Top 4 chunks are retrieved; the prompt restricts the model to them.
- Follow-ups are rewritten into standalone questions before retrieval.

## Test checklist (fill in your results)
| Test | Expected | Result |
|---|---|---|
| Question answered in the PDF | Correct answer and page | |
| Unrelated question | "I couldn't find that" | |
| Follow-up ("what about its cost?") | Uses context | |
| Scanned or empty PDF | Clear error | |
| Ollama stopped | Clear error | |

## Limitations
No OCR. Index is in memory and lost on restart. Sources are retrieved chunks, not proof that every claim is supported. Long documents are summarised from samples.
