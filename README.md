# Construction Revision Intelligence MVP

A focused prototype for comparing two versions of a single-page architectural drawing. It uploads PDFs, renders drawing previews, aligns the pages, and returns changed regions with a red/green overlay. Later steps will interpret changes and compare them with supporting documents.

## Repository layout

- `server/app/api/analyses.py` - upload, preview, and comparison routes.
- `server/app/services/comparison.py` - PDF rendering, alignment, and visual difference detection.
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

## Try the sample documents

Upload `samples/original.pdf` as `original`, `samples/revised.pdf` as `revised`, and optionally `samples/specification.pdf` as `supporting` using `POST /api/analyses`. Then call `POST /api/analyses/{run_id}/compare` and open the returned `overlay_url`.

The intended change is the D-204 clear opening note, from **900 mm** to **800 mm**. `samples/shifted-unchanged.pdf` contains the original drawing shifted within the page and should produce no content changes after alignment. `samples/expected-changes.json` records these expected outcomes. All sample documents are synthetic.

The current comparison thresholds are experimental. In the current baseline, the shift-only sample yields one false change box; the generated samples make that behavior reproducible for the next alignment fix. Findings are for human review and are not construction instructions.
