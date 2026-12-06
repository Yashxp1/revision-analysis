# Backend

The FastAPI application is in `app/`. From this directory:

```powershell
uv sync
uv run uvicorn app.main:app --reload
```

Interactive API documentation is at `http://127.0.0.1:8000/docs`.

To answer questions about a detected change, run Ollama locally and install the vision model:

```powershell
ollama pull qwen3-vl:4b-instruct
```

Ollama normally serves `http://127.0.0.1:11434`. Set `OLLAMA_URL` or `OLLAMA_MODEL` in the backend environment to change the address or model. The Gemini API key is no longer used.

## Current endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/analyses` | Upload original and revised single-page PDFs, plus up to three supporting PDFs. Returns a run ID and preview URLs. |
| `GET` | `/api/analyses/{run_id}/previews/original` | Render the original drawing as PNG. |
| `GET` | `/api/analyses/{run_id}/previews/revised` | Render the revised drawing as PNG. |
| `POST` | `/api/analyses/{run_id}/compare` | Align the drawings and return normalized change boxes and an overlay URL. |
| `GET` | `/api/analyses/{run_id}/overlay` | Return the red/green comparison PNG after comparison. |
| `POST` | `/api/analyses/{run_id}/questions` | Answer a question about one detected change using two aligned drawing crops and the local vision model. Body: `{"change_id": 1, "question": "What changed?"}`. |

Uploaded PDFs and generated results live under `.local/runs/` and are ignored by Git. The API currently works synchronously and keeps no database or accounts. The supporting PDFs are stored for a later retrieval phase; they do not affect comparison yet.

## Example in PowerShell

From the repository root, with the API running in another terminal:

```powershell
curl.exe -F "original=@samples/original.pdf;type=application/pdf" `
  -F "revised=@samples/revised.pdf;type=application/pdf" `
  -F "supporting=@samples/specification.pdf;type=application/pdf" `
  http://127.0.0.1:8000/api/analyses
```

Copy the returned `run_id` into `POST /api/analyses/{run_id}/compare` in the interactive docs. Open the returned `overlay_url` in a browser.
