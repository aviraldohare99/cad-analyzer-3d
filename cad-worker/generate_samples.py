from pathlib import Path
import trimesh

out_dir = Path("samples_3d")
out_dir.mkdir(exist_ok=True)

# Rev A: 120x80x10 mm base plate + 20 mm cylindrical boss at center
base_a = trimesh.creation.box(extents=[120.0, 80.0, 10.0])
boss_a = trimesh.creation.cylinder(radius=15.0, height=20.0, sections=32)
boss_a.apply_translation([0.0, 0.0, 15.0])
rev_a = trimesh.util.concatenate([base_a, boss_a])
rev_a.export(out_dir / "rev_a.stl")

# Rev B: Same base + boss, plus a 90x10x18 mm stiffening rib on the +Y side
rib_b = trimesh.creation.box(extents=[90.0, 10.0, 18.0])
rib_b.apply_translation([0.0, 25.0, 14.0])
rev_b = trimesh.util.concatenate([base_a, boss_a, rib_b])
rev_b.export(out_dir / "rev_b.stl")

print("Generated samples_3d/rev_a.stl and samples_3d/rev_b.stl")