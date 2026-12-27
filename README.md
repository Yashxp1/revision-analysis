# Construction Revision Intelligence MVP

[Watch the demo video](https://youtu.be/eiw3mebC2Ik)

A focused prototype for comparing two versions of a single-page architectural drawing. It uploads PDFs, renders drawing previews, aligns the pages, returns changed regions with a red/green overlay, and answers questions about a selected change using a local Ollama vision model. Supporting-document analysis is a later step.

## Screenshots

![Screenshot 1](screenshots/1.png)
![Screenshot 2](screenshots/2.png)
![Screenshot 3](screenshots/3.png)

## Repository layout

- `server/app/api/analyses.py` - upload, preview, and comparison routes.
- `server/app/services/comparison.py` - PDF rendering, alignment, and visual difference detection.
- `server/app/api/questions.py` - local vision questions about selected changes.
- `web/` - Next.js upload and comparison interface.
- `server/.local/runs/` - local analysis files generated at runtime; ignored by Git.
- `samples/` - synthetic PDFs and expected outcomes for development and demonstration.

## Run the API

Python 3.14 and [uv](https://docs.astral.sh/uv/) are required by the current backend configuration.

```powershell
cd server
uv sync
uv run uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. For API details, see [server/README.md](server/README.md).

For visual questions, start Ollama and pull `qwen3-vl:4b-instruct` before asking about a detected region.

## Run the frontend

With the API running, start the Next.js app in another terminal:

```powershell
cd web
npm install
npm run dev
```

If PowerShell blocks the `npm` script, use `npm.cmd` instead. Open `http://127.0.0.1:3000`. See [web/README.md](web/README.md) for frontend details. Deployment is outside the current MVP scope.

## Try the sample documents

Upload `samples/original.pdf` as `original`, `samples/revised.pdf` as `revised`, and optionally `samples/specification.pdf` as `supporting` using `POST /api/analyses`. Then call `POST /api/analyses/{run_id}/compare` and open the returned `overlay_url`.

The intended change is the D-204 clear opening note, from **900 mm** to **800 mm**. `samples/shifted-unchanged.pdf` contains the original drawing shifted within the page and should produce no content changes after alignment. `samples/expected-changes.json` records these expected outcomes. All sample documents are synthetic.

The current comparison thresholds are experimental. The synthetic shift-only sample is covered by a regression test and should return no content changes. Findings are for human review and are not construction instructions.
