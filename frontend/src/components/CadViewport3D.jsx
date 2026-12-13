import React, { Suspense, useMemo, Component } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Center, Html, useGLTF, Grid } from "@react-three/drei";

class ViewportErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Failed to load 3D model." };
  }
  componentDidUpdate(prevProps) {
    if (prevProps.resetKey !== this.props.resetKey && this.state.hasError) {
      this.setState({ hasError: false, message: "" });
    }
  }
  render() {
    if (this.state.hasError) {
      return (
        <div style={{ color: "#f87171", padding: "24px", textAlign: "center" }}>
          <strong>3D Viewport Error:</strong> {this.state.message}
          <div style={{ color: "#94a3b8", marginTop: "8px", fontSize: "13px" }}>
            Try re-uploading the 3D file so the worker can generate its .glb mesh.
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

function GlbModel({ url }) {
  const { scene } = useGLTF(url);
  const cloned = useMemo(() => scene.clone(), [scene]);
  return <primitive object={cloned} />;
}

function DiffPin({ pin }) {
  const isAdded = pin.changeType === "ADDED";
  const color = isAdded ? "#16a34a" : "#dc2626";

  return (
    <group position={pin.position}>
      <mesh>
        <sphereGeometry args={[2.5, 16, 16]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.6} />
      </mesh>
      <Html distanceFactor={150} center>
        <div
          style={{
            background: isAdded ? "rgba(22, 163, 74, 0.92)" : "rgba(220, 38, 38, 0.92)",
            color: "#fff",
            padding: "4px 8px",
            borderRadius: "6px",
            fontSize: "11px",
            fontWeight: 600,
            whiteSpace: "nowrap",
            boxShadow: "0 2px 8px rgba(0,0,0,0.35)",
            pointerEvents: "none",
          }}
        >
          {pin.changeType}: {pin.maxDeviation} mm
        </div>
      </Html>
    </group>
  );
}

export default function CadViewport3D({
  modelUrl,
  geometryMetricsJson,
  diff3d,
}) {
  const metrics = useMemo(() => {
    if (!geometryMetricsJson) return null;
    try {
      return typeof geometryMetricsJson === "string"
        ? JSON.parse(geometryMetricsJson)
        : geometryMetricsJson;
    } catch {
      return null;
    }
  }, [geometryMetricsJson]);

  const diffPins = diff3d?.diffPins || [];
  const deltas = diff3d?.deltas || null;

  return (
    <div style={{ position: "relative", width: "100%", height: "620px", background: "#0f172a", borderRadius: "8px", overflow: "hidden" }}>
      <ViewportErrorBoundary resetKey={modelUrl}>
        <Canvas shadows camera={{ position: [140, 110, 140], fov: 45 }}>
          <color attach="background" args={["#0f172a"]} />
          <ambientLight intensity={0.7} />
          <hemisphereLight intensity={0.6} groundColor="#1e293b" />
          <directionalLight position={[100, 150, 100]} intensity={1.2} castShadow />
          <directionalLight position={[-100, -50, -100]} intensity={0.4} />
          <Suspense
            fallback={
              <Html center>
                <div style={{ color: "#e2e8f0", fontSize: "14px" }}>Loading 3D mesh...</div>
              </Html>
            }
          >
            <Center>
              <GlbModel url={modelUrl} />
              {diffPins.map((pin, idx) => (
                <DiffPin key={idx} pin={pin} />
              ))}
            </Center>
          </Suspense>
          <Grid
            infiniteGrid
            fadeDistance={400}
            sectionColor="#334155"
            cellColor="#1e293b"
            position={[0, -25, 0]}
          />
          <OrbitControls makeDefault enableDamping dampingFactor={0.08} />
        </Canvas>
      </ViewportErrorBoundary>

      {metrics && (
        <div
          style={{
            position: "absolute",
            top: 12,
            left: 12,
            background: "rgba(15, 23, 42, 0.85)",
            color: "#f8fafc",
            padding: "10px 14px",
            borderRadius: "8px",
            border: "1px solid #334155",
            fontSize: "12px",
            lineHeight: 1.6,
          }}
        >
          <div style={{ fontWeight: 700, marginBottom: 4, color: "#38bdf8" }}>
            3D Geometry Metrics (Programmatic)
          </div>
          <div>
            <strong>Dimensions (X×Y×Z):</strong> {metrics.dimensions?.x} × {metrics.dimensions?.y} × {metrics.dimensions?.z} mm
          </div>
          <div>
            <strong>Volume:</strong> {metrics.volume} mm³
          </div>
          <div>
            <strong>Surface Area:</strong> {metrics.surfaceArea} mm²
          </div>
          <div>
            <strong>Mesh:</strong> {metrics.vertexCount} verts / {metrics.faceCount} faces{" "}
            <span style={{ color: metrics.isWatertight ? "#4ade80" : "#facc15" }}>
              ({metrics.isWatertight ? "Watertight" : "Non-manifold"})
            </span>
          </div>
        </div>
      )}

      {deltas && (
        <div
          style={{
            position: "absolute",
            bottom: 12,
            left: 12,
            background: "rgba(15, 23, 42, 0.9)",
            color: "#f8fafc",
            padding: "10px 14px",
            borderRadius: "8px",
            border: "1px solid #22c55e",
            fontSize: "12px",
            lineHeight: 1.6,
          }}
        >
          <div style={{ fontWeight: 700, marginBottom: 4, color: "#4ade80" }}>
            3D Revision Diff Summary
          </div>
          <div>
            <strong>Volume Δ:</strong> {deltas.volumeDelta > 0 ? "+" : ""}
            {deltas.volumeDelta} mm³ ({deltas.volumeDeltaPct > 0 ? "+" : ""}
            {deltas.volumeDeltaPct}%)
          </div>
          <div>
            <strong>Surface Area Δ:</strong> {deltas.surfaceAreaDelta > 0 ? "+" : ""}
            {deltas.surfaceAreaDelta} mm²
          </div>
          <div>
            <strong>Detected Regions:</strong> {diffPins.length} pin(s)
          </div>
        </div>
      )}
    </div>
  );
}