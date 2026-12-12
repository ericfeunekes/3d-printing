"""Build a static lower-handle seat candidate from the Revision C world meshes.

Usage: python compare_receiver_seats.py PROJECT_ROOT OUTPUT_DIR
Dependencies: numpy, trimesh, shapely, manifold3d. Source/output units are mm.
GLB alone is in metres. No force or material properties enter this analysis.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh as tm
from shapely.geometry import Point, box as rectangle

BOTTOM, TOP = 10.0, 11.04
KEY_TIP = 10.90
HALF_LENGTH, INNER_EDGE, OUTER_EDGE = 6.0, 4.20, 6.60
SITES = ("bottom-front", "bottom-middle", "bottom-rear")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def solid(mesh):
    data = mf.Mesh64(np.asarray(mesh.vertices, dtype=np.float64),
                     np.asarray(mesh.faces, dtype=np.uint64))
    result = mf.Manifold(data)
    if result.status() != mf.Error.NoError:
        raise ValueError(str(result.status()))
    return result


def mesh(shape):
    data = shape.to_mesh64()
    return tm.Trimesh(np.asarray(data.vert_properties)[:, :3], np.asarray(data.tri_verts))


def placed_box(bounds, frame):
    lo, hi = np.asarray(bounds)
    return mf.Manifold.cube(hi - lo).translate(lo).transform(frame[:3])


def washer(diameter, bore, thickness):
    outer = mf.Manifold.cylinder(thickness, diameter / 2, diameter / 2, 256)
    inner = mf.Manifold.cylinder(thickness, bore / 2, bore / 2, 256)
    return outer - inner


def group_scene(parts, destination):
    scene = tm.Scene()
    for name, geometry, color in parts:
        item = geometry.copy()
        item.visual.face_colors = color
        item.apply_scale(.001)
        scene.add_geometry(item, node_name=name)
    scene.export(destination)


def write_solid(shape, path):
    native = mesh(shape)
    native.export(path)
    loaded = tm.load_mesh(path, process=True)
    loaded.process(validate=True)
    # Serialization can collapse two edges to identical single-precision
    # vertices. Validate the persisted topology with the same cleanup as C.
    if not loaded.is_watertight:
        raise RuntimeError(f"Open STL after export: {path}, {len(loaded.edges_unique)} unique edges")
    if not loaded.is_winding_consistent or not loaded.is_volume or len(loaded.split()) != 1:
        raise RuntimeError(f"Invalid or disconnected STL: {path}")
    return loaded


def support_areas(radius, bore_radius, x, y):
    center = Point(x, y)
    footprint = center.buffer(radius, quad_segs=256).difference(center.buffer(bore_radius, quad_segs=256))
    return [footprint.intersection(rectangle(-HALF_LENGTH, a, HALF_LENGTH, b)).area
            for a, b in ((-OUTER_EDGE, -INNER_EDGE), (INNER_EDGE, OUTER_EDGE))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    project, out = args.project.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = project / "design-c/joints/lower-assembly.json"
    source_path = project / "assembly-study/parts/assembled-04.stl"
    manifest = json.loads(manifest_path.read_text())
    source = solid(tm.load_mesh(source_path))
    handle = source
    sites = {}
    by_site = {}
    for j in manifest["joints"]:
        name = j["id"]
        frame = np.asarray(j["adapter_local_to_assembly"])
        endpoints = [(-OUTER_EDGE, -INNER_EDGE), (INNER_EDGE, OUTER_EDGE)]
        additions = [placed_box([[-HALF_LENGTH, a, BOTTOM], [HALF_LENGTH, b, TOP]], frame)
                     for a, b in endpoints]
        overlap = [(part ^ source).volume() for part in additions]
        if min(overlap) < 1:
            raise RuntimeError("Integral land lacks fusion into original receiver")
        joined = additions[0] + additions[1]
        handle += joined
        by_site[name] = (j, frame, joined)
        sites[name] = {"source_overlap_mm3_per_pad": overlap,
                       "added_material_mm3": (joined - source).volume()}
    if set(sites) != set(SITES):
        raise RuntimeError("Expected three C lower stations")
    # The unsimplified Boolean round-trips as one closed STL. Preserve
    # original receiver triangles everywhere the six pads leave them intact.
    ideal_handle = handle
    path = out / "original-handle-with-six-integral-lands-assembled-mm.stl"
    loaded = write_solid(handle, path)
    exported = solid(loaded)
    geometry_audit = {
        "reopened_faces": len(loaded.faces), "reopened_watertight": loaded.is_watertight,
        "reopened_single_solid": len(loaded.split()) == 1,
        "source_volume_mm3": source.volume(), "ideal_added_mm3": ideal_handle.volume() - source.volume(),
        "ideal_source_removed_mm3": (source - ideal_handle).volume(),
        "reopened_source_removed_mm3": (source - exported).volume(),
        "reopened_source_added_mm3": (exported - source).volume(),
        "reopened_ideal_symmetric_difference_mm3": (ideal_handle - exported).volume() + (exported - ideal_handle).volume()}
    for name in SITES:
        j, frame, local_additions = by_site[name]
        row = sites[name]
        def world_stl(role):
            return tm.load_mesh(project / f"design-c/joints/assembled/{name}--{role}.stl")
        # Key translation along the insertion axis is contained in the
        # rectangular superset of the key up through the pad plane.
        sweep = placed_box([[-7.5, -3.7, -30.0], [7.5, 3.7, 12.0]], frame)
        row["pad_key_insertion_sweep_overlap_mm3"] = (sweep ^ local_additions).volume()
        row["pad_to_swept_key_lateral_gap_per_side_mm"] = INNER_EDGE - 3.7
        row["reopened_handle_installed_adapter_overlap_mm3"] = (exported ^ solid(world_stl("conforming-keyed-adapter"))).volume()
        if max(row["pad_key_insertion_sweep_overlap_mm3"], row["reopened_handle_installed_adapter_overlap_mm3"]) > 1e-4:
            raise RuntimeError("Key clearance failed")
        shell_path = project / next(s["path"] for s in manifest["replacement_shells"] if s["source_id"] == j["shell_object"])
        shell = solid(tm.load_mesh(shell_path))
        row["pad_shell_overlap_mm3"] = (shell ^ local_additions).volume()
        # Cut only for review. Each window includes original receiver, actual
        # local shell and adapter, seated ideal washer, and stock screw head.
        window = placed_box([[-18.,-14.,-17.],[18.,14.,24.]],frame)
        local_export = exported ^ window
        view_parts = [("revised_handle", mesh(local_export), [220,146,89,255]),
                      ("reinforced_shell", mesh(shell ^ window), [139,166,185,200]),
                      ("keyed_adapter", world_stl("conforming-keyed-adapter"), [54,141,155,255]),
                      ("inner_washer", world_stl("inner-M5-wide-washer-reference"), [178,180,188,255])]
        # In the seated witness the washer moves inward to the receiver. The
        # washer/nut/screw translate together off the inner washer; do not
        # depict an impossible clamp with the bolt fixed at its nominal pose.
        delta = j["outer_washer_local_z_mm"] - TOP
        for part in ("outer-M4-wide-washer-reference","shoulder-bolt-reference","M4-nyloc-envelope-reference"):
            moved = world_stl(part)
            moved.apply_translation(-delta * frame[:3,2])
            view_parts.append((part, moved, [158,166,180,255]))
        group_scene(view_parts, out / f"{name}-seated-witness.glb")
        approaches = []
        # Check two OD limits and bore limits as pairs; bore does not touch a
        # land (R2.24 vs nearest centered edge 4.20). Test translated washers
        # separately, never assign a force to the displaced poses.
        for diameter, bore, thick in [(11.3,4.48,1.3),(12.,4.3,1.6),(12.,4.48,1.9)]:
            ring = washer(diameter, bore, thick)
            # Extruding the annulus covers every axial position of the washer
            # during its approach from the open stack to the seated receiver.
            swept_ring = washer(diameter, bore, thick + delta)
            for offset in [0., .44, 1.0]:
                # 1 mm is a stress case for a loose washer over a thread neck.
                angles = [0] if offset == 0. else list(range(0, 360, 45))
                for angle in angles:
                    x = offset * math.cos(math.radians(angle))
                    y = offset * math.sin(math.radians(angle))
                    def interference(z):
                        posed = ring.translate((x, y, z)).transform(frame[:3])
                        return (posed ^ local_export).volume()
                    sweep_pose = swept_ring.translate((x,y,TOP)).transform(frame[:3])
                    continuous_intersection = (sweep_pose ^ local_export).volume()
                    areas = support_areas(diameter/2, bore/2, x, y)
                    # Direct intersections at static/open, seated and 0.01 mm
                    # penetration establish position plus derivative/contact area.
                    clear = interference(TOP + .01)
                    seated = interference(TOP)
                    intrusion = interference(TOP - .01)
                    area_inferred = (intrusion-seated)/.01
                    if min(areas) <= 0 or clear > 1e-5 or seated > .0005 or continuous_intersection > .0005 or abs(area_inferred - sum(areas)) > .03:
                        raise RuntimeError(f"Washer seating check failed: {name}, {diameter}, {angle}, {areas}, {area_inferred}, {seated}")
                    approaches.append({"od_mm":diameter,"id_mm":bore,"thickness_mm":thick,
                        "offset_xy_mm":[x,y],"open_intersection_mm3":clear,"seated_intersection_mm3":seated,
                        "continuous_open_to_seated_intersection_mm3":continuous_intersection,
                        "after_0_01mm_intersection_mm3":intrusion,"planar_support_mm2_per_side":areas,
                        "reopened_intersection_inferred_total_support_mm2":area_inferred})
        row.update({"nominal_radial_approach_to_first_contact_mm":delta,
                    "key_tip_recess_at_lands_mm":TOP-KEY_TIP,
                    "proposed_shorter_key_tip_recess_mm":TOP-(KEY_TIP-.32),
                    "checks":approaches})
    table = {"description":"Unloaded rigid static seating of a non-clamping, positively captured lower handle. Closure means inward metal-stack translation relative to stationary receiver/key, no torque, deformation, strength or life prediction.",
             "input_sha256":{str(p.relative_to(project)):digest(p) for p in [source_path,manifest_path]},
             "params":{"local_pad_extent_x_mm":[-HALF_LENGTH,HALF_LENGTH],"local_pad_abs_y_mm":[INNER_EDGE,OUTER_EDGE],"local_pad_z_mm":[BOTTOM,TOP],"key_tip_unmodified_z_mm":KEY_TIP},
             "geometry_audit":geometry_audit,"sites":sites}
    table["output_sha256"] = {p.name:digest(p) for p in sorted(out.iterdir())
                              if p.suffix in {".stl",".glb"}}
    (out / "receiver-seat-results.json").write_text(json.dumps(table,indent=2)+"\n")
    print(json.dumps(geometry_audit, indent=2))
    for name,row in sites.items():
        areas=[v["planar_support_mm2_per_side"] for v in row["checks"]]
        print(name,"checks",len(areas),"one-side minimum",min(min(a) for a in areas),
              "total range",min(map(sum,areas)),max(map(sum,areas)),"added mm3",row["added_material_mm3"])


if __name__ == "__main__":
    main()
