# System Architecture

## High-Level Topology

```text
+-----------------------+        HTTP/REST         +-------------------------+
|   React 19 Frontend   | <----------------------> |  Spring Boot 4 Backend  |
|  (Three.js / R3F /    |   Upload / Poll / GLB    |   (Java 21, Port 8080)  |
|   Zoom-Pan, :5173)    |                          +------------+------------+
+-----------------------+                                       |
                                          +---------------------+---------------------+
                                          |                                           |
                                 JPA / JDBC                                  HTTP/1.1 JSON
                                          |                                 (File Paths Only)
                                          v                                           v
                              +-----------------------+                   +-----------------------+
                              |    PostgreSQL 16      |                   |  FastAPI CAD Worker   |
                              |     (Port 5432)       |                   | (Trimesh/SciPy, :8001)|
                              +-----------------------+                   +-----------+-----------+
                                                                                      |
                                          +-------------------------------------------+
                                          |        Shared Docker Volume (/app/uploads)
                                          v
                              [ Raw .stl/.obj/.png ]  +  [ Converted .glb ]
```

## Service Responsibilities

| Service | Container | Responsibilities |
| :--- | :--- | :--- |
| **Frontend** | `cad-frontend` | Dual-mode inspector UI: switches automatically between `react-zoom-pan-pinch` (2D) and Three.js / React Three Fiber (`CadViewport3D`) for 3D models. Polls async job status and renders metrics HUDs and 3D diff pins. |
| **Backend** | `cad-backend` | Central API gateway and orchestrator. Handles file uploads, async job lifecycle, PostgreSQL persistence (assets, BOM, callouts, audit logs), 2D Gemini Vision calls, 3D worker delegation, and `.glb`/image streaming. |
| **CAD Worker** | `cad-worker` | Stateless Python geometry engine. Parses `.stl`, `.obj`, `.ply`, `.glb`, and `.gltf` via `trimesh`, extracts deterministic geometry metrics, exports web-ready `.glb` meshes, and runs `cKDTree` spatial revision diffs. |
| **Database** | `cad-postgres` | Stores `drawings` (including `asset_type`, `render_filename`, `geometry_metrics_json`), `extraction_jobs`, `bom_items`, `callouts`, and `audit_logs`. |

## Key Design Decisions

1. **Shared Volume + JSON Path Exchange (Backend ↔ CAD Worker)**
   * Both `cad-backend` and `cad-worker` mount the same `/app/uploads` Docker volume.
   * Instead of re-streaming large 3D meshes over HTTP multipart requests, Spring Boot writes the uploaded file once and sends a lightweight JSON payload (`file_path`, `output_name`) to FastAPI.
   * `cad-worker` reads the raw mesh from `/app/uploads`, writes the converted `.glb` back to `/app/uploads`, and returns the filename and metrics JSON. Spring Boot then streams the `.glb` to the browser via `GET /api/drawings/{id}/model`.

2. **Explicit HTTP/1.1 Between Spring Boot and Uvicorn**
   * `CadWorkerService` configures Java's `HttpClient` with `HttpClient.Version.HTTP_1_1` on `JdkClientHttpRequestFactory`.
   * This prevents HTTP/2 cleartext (`h2c`) upgrade handshakes that cause Uvicorn to drop POST request bodies.

3. **Hybrid Deterministic + AI Processing**
   * **3D CAD models** bypass LLMs completely—dimensions, volume, surface area, watertightness, and revision diffs are computed deterministically with `trimesh` and `scipy.spatial.cKDTree` (25,000 surface samples, 2.0 mm deviation threshold).
   * **2D drawings** use Google Gemini Vision for OCR/layout extraction and visual region diffing, while keeping BOM row diffing deterministic in Java.

4. **Async Job Polling**
   * `POST /api/drawings/upload` returns `202 Accepted` immediately with an `ExtractionJob` ID.
   * Heavy processing (3D mesh conversion or Gemini Vision inference) runs asynchronously while the frontend polls `GET /api/jobs/{jobId}` until `COMPLETED` or `FAILED`.

5. **Frontend Resilience & Coordinate Alignment**
   * `CadViewport3D` wraps the Three.js `<Canvas>` in a React `ErrorBoundary` keyed by `modelUrl` so a missing or corrupt `.glb` never crashes the surrounding inspector UI.
   * Both `<GlbModel>` and `<DiffPin>` are mounted inside the same Drei `<Center>` group so 3D diff pins stay aligned with the centered mesh.

## Data Flow (3D Upload & Diff)

1. **Upload:** User uploads `rev_a.stl` → `POST /api/drawings/upload` saves the file to `/app/uploads` and returns `202 Accepted` with `jobId`.
2. **Analyze:** Async worker calls `POST http://cad-worker:8001/analyze` with `{ "file_path": "/app/uploads/...", "output_name": "..." }`.
3. **Convert & Persist:** `cad-worker` exports `.glb` to `/app/uploads` and returns metrics → Spring Boot saves `renderFilename` and `geometryMetricsJson` to PostgreSQL and marks the job `COMPLETED`.
4. **Render:** Frontend fetches `GET /api/drawings/{id}` and streams `GET /api/drawings/{id}/model` into Three.js.
5. **Diff:** User compares Rev A vs. Rev B → `POST /api/diff` calls `POST http://cad-worker:8001/diff` with both file paths → returns volume/surface-area deltas and `[x, y, z]` `ADDED`/`REMOVED` pins rendered live in the 3D viewport.