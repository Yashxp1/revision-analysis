# Revision Intelligence frontend

The local Next.js interface uploads two single-page PDF drawings to the FastAPI backend, starts visual comparison, and displays the overlay, previews, and selectable changed regions.

## Run locally

Start the backend from `server/`:

```powershell
uv run uvicorn app.main:app --reload
```

In another terminal, start the frontend from `web/`:

```powershell
npm install
npm run dev
```

On Windows PowerShell, use `npm.cmd` if `npm` is blocked by the script execution policy. Open `http://127.0.0.1:3000`. The frontend proxies `/api/*` to `http://127.0.0.1:8000` by default, so no browser CORS setup is needed. To use another backend address, set `FASTAPI_URL` before starting Next.js.

Upload `samples/original.pdf` and `samples/revised.pdf` from the repository root to try the known change. The interface accepts up to three supporting PDFs, but the current backend does not yet analyze their contents.

## Current scope

- Visual changes are detected by the backend and shown as selectable regions on the aligned overlay.
- Red marks removed or lighter pixels; green marks added or darker pixels.
- The result is not persisted in the browser after refresh. Uploaded files and generated results remain in the backend's local run directory.
- A selected change can be sent to a local Ollama vision model for interpretation. Start Ollama, pull `qwen3-vl:4b-instruct`, and run FastAPI with `uv run fastapi dev app/main.py`. Set `OLLAMA_MODEL` or `OLLAMA_URL` if you use another local model or address.
- Cross-document conflicts and downstream impacts are later MVP steps. Supporting PDFs are not sent to the model yet.
