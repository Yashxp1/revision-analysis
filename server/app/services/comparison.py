import json
from pathlib import Path

import cv2
import numpy as np
import pymupdf

DPI = 150

def render_gray(pdf_path: Path) -> np.ndarray:
    with pymupdf.open(pdf_path) as pdf:
        pix = pdf[0].get_pixmap(
            dpi=DPI,
            colorspace=pymupdf.csGRAY,
            alpha=False,
        )

    return (
        np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width).copy()
    )

def compare_drawings(run_dir: Path) -> dict:
    before = render_gray(run_dir / "original.pdf")
    after = render_gray(run_dir / "revised.pdf")

    if before.shape != after.shape:
        raise ValueError("Drawing pages must have the same dimensions")

    height, width = before.shape

    scale = min(1.0, 1200 / max(height, width))
    size = (round(width * scale), round(height * scale))
    before_small = cv2.resize(before, size, interpolation=cv2.INTER_AREA)
    after_small = cv2.resize(after, size, interpolation=cv2.INTER_AREA)

    before_small = cv2.GaussianBlur(before_small, (5, 5), 0)
    after_small = cv2.GaussianBlur(after_small, (5, 5), 0)

    warp = np.eye(2, 3, dtype=np.float32)
    criteria = (
        cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT,
        100,
        1e-6,
    )

    try:
        score, warp = cv2.findTransformECC(
            before_small,
            after_small,
            warp,
            cv2.MOTION_TRANSLATION,
            criteria,
        )
    except cv2.error as exc:
        raise ValueError("Could not align these drawings") from exc

    if score < 0.70:
        raise ValueError("Drawings did not align reliably")

    warp[:, 2] /= scale
    aligned = cv2.warpAffine(
        after,
        warp,
        (width, height),
        flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
        borderValue=255,
    )
    valid = (
        cv2.warpAffine(
            np.full_like(after, 255),
            warp,
            (width, height),
            flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP,
            borderValue=0,
        )
        > 0
    )

    before_soft = cv2.GaussianBlur(before, (5, 5), 0)
    after_soft = cv2.GaussianBlur(aligned, (5, 5), 0)
    difference = cv2.absdiff(before_soft, after_soft)

    changed_mask = (difference > 50) & valid
    removed = changed_mask & (before_soft < after_soft)
    added = changed_mask & (after_soft < before_soft)
    changed = changed_mask.astype(np.uint8) * 255

    grouped = cv2.dilate(changed, np.ones((5, 5), np.uint8), iterations=1)

    count, _, stats, _ = cv2.connectedComponentsWithStats(grouped)
    boxes = []

    for index in range(1, count):
        x, y, box_width, box_height, _ = stats[index]
        changed_pixels = np.count_nonzero(
            changed[y : y + box_height, x : x + box_width]
        )
        if changed_pixels < 40:
            continue

        boxes.append(
            {
                "id": len(boxes) + 1,
                "bbox": {
                    "x": x / width,
                    "y": y / height,
                    "width": box_width / width,
                    "height": box_height / height,
                },
                "changed_pixels": int(changed_pixels),
            }
        )

    overlay = cv2.cvtColor(aligned, cv2.COLOR_GRAY2BGR)
    overlay[removed] = (0, 0, 255)
    overlay[added] = (0, 180, 0)

    if not cv2.imwrite(str(run_dir / "overlay.png"), overlay):
        raise RuntimeError("Could not save comparison overlay")
    if not cv2.imwrite(str(run_dir / "original_render.png"), before):
        raise RuntimeError("Could not save original drawing render")
    if not cv2.imwrite(str(run_dir / "revised_aligned.png"), aligned):
        raise RuntimeError("Could not save aligned drawing render")

    result = {
        "image_width": width,
        "image_height": height,
        "alignment_score": float(score),
        "changes": boxes,
    }
    (run_dir / "comparison.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    return result
