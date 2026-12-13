import io
import os
from pathlib import Path
from typing import Any

import trimesh
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from scipy.spatial import cKDTree

app = FastAPI(title="CAD 3D Geometry Worker")

UPLOAD_DIR = Path(os.getenv("APP_UPLOAD_DIR", "/app/uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class AnalyzeRequest(BaseModel):
    file_path: str
    output_name: str = ""


class DiffRequest(BaseModel):
    rev_a_path: str
    rev_b_path: str
    tolerance: float = 2.0


def load_mesh_from_path(file_path: str) -> trimesh.Trimesh:
    path = Path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

    ext = path.suffix.lower().lstrip(".")
    if ext not in {"stl", "obj", "ply", "glb", "gltf"}:
        raise HTTPException(status_code=400, detail=f"Unsupported 3D format: .{ext}")

    loaded = trimesh.load(io.BytesIO(path.read_bytes()), file_type=ext, force="mesh")
    if isinstance(loaded, trimesh.Scene):
        loaded = loaded.dump(concatenate=True)
    if not isinstance(loaded, trimesh.Trimesh) or len(loaded.vertices) == 0:
        raise HTTPException(status_code=422, detail="Could not parse valid 3D mesh geometry.")
    return loaded


def extract_metrics(mesh: trimesh.Trimesh) -> dict[str, Any]:
    bounds = mesh.bounds
    extents = mesh.extents
    com = mesh.center_mass if mesh.is_watertight else mesh.centroid
    return {
        "volume": round(float(abs(mesh.volume)), 3),
        "surfaceArea": round(float(mesh.area), 3),
        "vertexCount": int(len(mesh.vertices)),
        "faceCount": int(len(mesh.faces)),
        "isWatertight": bool(mesh.is_watertight),
        "dimensions": {
            "x": round(float(extents[0]), 3),
            "y": round(float(extents[1]), 3),
            "z": round(float(extents[2]), 3),
        },
        "boundsMin": [round(float(v), 3) for v in bounds[0]],
        "boundsMax": [round(float(v), 3) for v in bounds[1]],
        "centerOfMass": [round(float(v), 3) for v in com],
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
def analyze_model(req: AnalyzeRequest):
    mesh = load_mesh_from_path(req.file_path)
    metrics = extract_metrics(mesh)

    stem = Path(req.output_name).stem if req.output_name else Path(req.file_path).stem
    glb_filename = f"{stem}.glb"
    glb_path = UPLOAD_DIR / glb_filename
    mesh.export(glb_path, file_type="glb")

    return {
        "glbFilename": glb_filename,
        "metrics": metrics,
    }


@app.post("/diff")
def diff_models(req: DiffRequest):
    mesh_a = load_mesh_from_path(req.rev_a_path)
    mesh_b = load_mesh_from_path(req.rev_b_path)

    metrics_a = extract_metrics(mesh_a)
    metrics_b = extract_metrics(mesh_b)

    sample_count = 25000
    pts_a, _ = trimesh.sample.sample_surface(mesh_a, sample_count)
    pts_b, _ = trimesh.sample.sample_surface(mesh_b, sample_count)

    tree_a = cKDTree(pts_a)
    tree_b = cKDTree(pts_b)

    dist_b_to_a, _ = tree_a.query(pts_b)
    added_pts = pts_b[dist_b_to_a > req.tolerance]

    dist_a_to_b, _ = tree_b.query(pts_a)
    removed_pts = pts_a[dist_a_to_b > req.tolerance]

    pins = []
    if len(added_pts) > 25:
        centroid = added_pts.mean(axis=0)
        pins.append({
            "changeType": "ADDED",
            "position": [round(float(v), 3) for v in centroid],
            "maxDeviation": round(float(dist_b_to_a.max()), 3),
            "affectedRatio": round(float(len(added_pts) / sample_count), 4),
            "description": f"Added 3D geometry detected (max deviation {dist_b_to_a.max():.2f} mm).",
        })

    if len(removed_pts) > 25:
        centroid = removed_pts.mean(axis=0)
        pins.append({
            "changeType": "REMOVED",
            "position": [round(float(v), 3) for v in centroid],
            "maxDeviation": round(float(dist_a_to_b.max()), 3),
            "affectedRatio": round(float(len(removed_pts) / sample_count), 4),
            "description": f"Removed 3D geometry detected (max deviation {dist_a_to_b.max():.2f} mm).",
        })

    vol_delta = round(metrics_b["volume"] - metrics_a["volume"], 3)
    vol_delta_pct = (
        round((vol_delta / metrics_a["volume"]) * 100.0, 2)
        if metrics_a["volume"] > 0
        else 0.0
    )

    return {
        "revAMetrics": metrics_a,
        "revBMetrics": metrics_b,
        "deltas": {
            "volumeDelta": vol_delta,
            "volumeDeltaPct": vol_delta_pct,
            "surfaceAreaDelta": round(metrics_b["surfaceArea"] - metrics_a["surfaceArea"], 3),
            "dimensionsDelta": {
                axis: round(metrics_b["dimensions"][axis] - metrics_a["dimensions"][axis], 3)
                for axis in ("x", "y", "z")
            },
        },
        "diffPins": pins,
    }