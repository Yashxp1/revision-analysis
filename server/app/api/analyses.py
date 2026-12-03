from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

import pymupdf
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from ..services.comparison import compare_drawings

router = APIRouter()
RUNS_DIR = Path(__file__).resolve().parents[2] / ".local" / "runs"
MAX_BYTES = 20 * 1024 * 1024


async def read_pdf(upload: UploadFile, *, drawing: bool) -> bytes:
    data = await upload.read(MAX_BYTES + 1)

    if not data:
        raise HTTPException(400, f"{upload.filename}: empty file")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, f"{upload.filename}: exceeds 20 MB")

    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise ValueError("password protected")
            pages = pdf.page_count
    except Exception as exc:
        raise HTTPException(400, f"{upload.filename}: invalid PDF") from exc

    if drawing and pages != 1:
        raise HTTPException(400, "Drawing must have exactly one page")
    return data


@router.post("/analyses", status_code=201)
async def create_analysis(
    original: UploadFile = File(...),
    revised: UploadFile = File(...),
    supporting: list[UploadFile] | None = File(default=None),
):
    supporting = supporting or []
    if len(supporting) > 3:
        raise HTTPException(400, "Upload at most three supporting PDFs")

    original_data = await read_pdf(original, drawing=True)
    revised_data = await read_pdf(revised, drawing=True)
    supporting_data = [await read_pdf(file, drawing=False) for file in supporting]

    run_id = uuid4().hex
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True)

    (run_dir / "original.pdf").write_bytes(original_data)
    (run_dir / "revised.pdf").write_bytes(revised_data)

    for index, data in enumerate(supporting_data):
        (run_dir / f"support_{index}.pdf").write_bytes(data)

    return {
        "run_id": run_id,
        "supporting_count": len(supporting_data),
        "original_preview": f"/api/analyses/{run_id}/previews/original",
        "revised_preview": f"/api/analyses/{run_id}/previews/revised",
    }


@router.get("/analyses/{run_id}/previews/{kind}")
def get_preview(run_id: str, kind: Literal["original", "revised"]):
    try:
        safe_id = UUID(run_id).hex
    except ValueError as exc:
        raise HTTPException(400, "Invalid run ID") from exc

    path = RUNS_DIR / safe_id / f"{kind}.pdf"
    if not path.is_file():
        raise HTTPException(404, "Drawing not found")

    with pymupdf.open(path) as pdf:
        png = pdf[0].get_pixmap(dpi=150, alpha=False).tobytes("png")
    return Response(content=png, media_type="image/png")


@router.post("/analyses/{run_id}/compare")
def compare_analysis(run_id: str):
    try:
        safe_id = UUID(run_id).hex
    except ValueError as exc:
        raise HTTPException(400, "Invalid run ID") from exc

    run_dir = RUNS_DIR / safe_id
    if not (run_dir / "original.pdf").is_file():
        raise HTTPException(404, "Analysis not found")

    try:
        result = compare_drawings(run_dir)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    result["overlay_url"] = f"/api/analyses/{safe_id}/overlay"
    return result


@router.get("/analyses/{run_id}/overlay")
def get_overlay(run_id: str):
    try:
        safe_id = UUID(run_id).hex
    except ValueError as exc:
        raise HTTPException(400, "Invalid run ID") from exc

    path = RUNS_DIR / safe_id / "overlay.png"
    if not path.is_file():
        raise HTTPException(404, "Run comparison first")
    return FileResponse(path, media_type="image/png")
