# Drawing & 3D CAD Analyzer + Revision Diff Engine

Full-stack engineering asset analysis and revision diffing platform supporting both **2D engineering drawings** (AI-powered title block, BOM, callout extraction & visual diff) and **3D CAD meshes** (programmatic geometry metrics, interactive WebGL inspection, and KD-Tree spatial revision diffing).

![3D CAD Revision Diff Demo](docs/3d-diff-demo.png)

## Features

### 3D CAD Pipeline (`.stl`, `.obj`, `.ply`, `.glb`, `.gltf`)
* **Programmatic Geometry Extraction:** Computes exact bounding-box dimensions (X × Y × Z), volume (mm³), surface area (mm²), vertex/face counts, center of mass, and watertightness via `trimesh`.
* **Automatic GLB Conversion:** Converts uploaded CAD meshes into browser-ready `.glb` assets streamed from Spring Boot.
* **Interactive 3D Viewport:** Built with Three.js, React Three Fiber, and Drei with orbit/pan/zoom controls, metrics HUD, and resilient React Error Boundaries.
* **3D Spatial Revision Diffing:** Compares Rev A vs. Rev B using surface point-cloud sampling and `scipy.spatial.cKDTree` to calculate volume/surface-area deltas and anchor interactive `ADDED` / `REMOVED` 3D diff pins directly onto changed geometry.

### 2D Engineering Drawing Pipeline (`.png`, `.jpg`, `.jpeg`)
* **Structured Extraction:** Uses Google Gemini Vision API to extract Title Block metadata, Bill of Materials (BOM), and GD&T callouts with bounding-box coordinates.
* **Interactive 2D Canvas:** Pan/zoom blueprint viewer with toggleable BOM, Callout, and Diff overlays.
* **Inline BOM Editing & Audit Trail:** Engineers can override extracted BOM rows with full change-history auditing in PostgreSQL.
* **2D Revision Diff:** Combines deterministic BOM row diffing with AI visual region diffing.

## Tech Stack

| Service | Container | Stack | Port |
| :--- | :--- | :--- | :--- |
| **Frontend** | `cad-frontend` | React 19, Vite, Three.js, `@react-three/fiber`, `@react-three/drei` | `5173` |
| **Backend** | `cad-backend` | Java 21, Spring Boot 4.2.0, Spring Data JPA, RestClient | `8080` |
| **CAD Worker** | `cad-worker` | Python 3.11, FastAPI, Uvicorn, Trimesh, SciPy | `8001` |
| **Database** | `cad-postgres` | PostgreSQL 16 | `5432` |

## Quick Start (Docker Compose)

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Add your `GEMINI_API_KEY` to `.env` (required for 2D blueprint extraction; 3D CAD analysis runs 100% locally).

2. **Build and launch all 4 containers:**
   ```bash
   docker compose up --build
   ```

3. **Generate sample 3D test revisions (`rev_a.stl` and `rev_b.stl`):**
   ```bash
   docker exec cad-worker python generate_samples.py
   docker cp cad-worker:/app/samples_3d ./samples_3d
   ```

4. **Test the 3D pipeline:**
   * Open `http://localhost:5173`
   * Upload `samples_3d/rev_a.stl` and `samples_3d/rev_b.stl`
   * Select Rev A vs. Rev B in the top bar and click **Compare** to inspect volume deltas and 3D diff pins.

## API Overview

* `POST /api/drawings/upload` — Upload a 2D image or 3D CAD mesh; queues async extraction.
* `GET /api/jobs/{jobId}` — Poll extraction job status (`QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`).
* `GET /api/drawings` — List all uploaded 2D/3D assets.
* `GET /api/drawings/{id}` — Fetch asset metadata, geometry metrics, BOM, callouts, and audit logs.
* `GET /api/drawings/{id}/model` — Stream converted `.glb` binary (`model/gltf-binary`).
* `GET /api/drawings/{id}/image` — Stream 2D blueprint image.
* `PATCH /api/bom/{itemId}` — Update a BOM item and record an audit log entry.
* `POST /api/diff` — Compare two revisions (routes automatically to 3D KD-Tree diff or 2D BOM + visual diff).

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the container topology, shared volume design, and key engineering decisions.