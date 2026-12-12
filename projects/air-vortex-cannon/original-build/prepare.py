"""Prepare egordv's original air toy and two front-handle clip samples in Bambu Studio."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import trimesh


PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / "source/egordv"
MODEL = "https://makerworld.com/en/models/442826-air-vortex-cannon#profileId-348811"
LICENSE = "https://creativecommons.org/licenses/by-nc-sa/4.0/"


def originals():
    inventory = json.loads((SOURCE / "mesh-inventory.json").read_text())
    meshes = {}
    for record in inventory["objects"]:
        path = SOURCE / record["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"Original mesh changed: {path}")
        number = int(path.name.split("_")[1])
        meshes[number] = trimesh.load_mesh(path)
    if set(meshes) != set(range(1, 18)):
        raise ValueError("Expected all 17 original parts")
    return meshes


def front_samples(meshes):
    assembly = json.loads((PROJECT / "assembly-study/core-assembly.json").read_text())
    front = next(joint for joint in assembly["joints"] if joint["id"] == "bottom-front")
    box = trimesh.creation.box([40, 42, 48])
    box.apply_translation(np.array(front["inner_surface_center_mm"]) + [0, -5, -4])
    cuts = []
    for number in (front["shell_object"], front["rail_object"]):
        transform = assembly["source_transforms"][str(number)]
        cutter = box.copy().apply_transform(np.linalg.inv(transform))
        cuts.append(trimesh.boolean.intersection([meshes[number], cutter], engine="manifold"))
    return cuts


def profiles(directory, work):
    presets = {}
    for path in directory.rglob("*.json"):
        preset = json.loads(path.read_text())
        if "name" in preset:
            presets[preset["name"]] = preset

    def resolve(name):
        preset = presets[name]
        result = resolve(preset["inherits"]) if "inherits" in preset else {}
        for include in preset.get("include", []):
            result.update(resolve(include))
        result.update({key: value for key, value in preset.items() if key not in ("inherits", "include")})
        return result

    machine = resolve("Bambu Lab X2D 0.4 nozzle")
    machine["extruder_nozzle_stats"] = ["Standard#1", "Standard#1"]
    filament = resolve("Generic PETG @BBL X2D 0.4 nozzle")
    process = resolve("0.20mm Standard @BBL X2D")
    title = "Air toy - original PETG 0.20"
    process.update(
        name=title, print_settings_id=title, curr_bed_type="Textured PEI Plate",
        wall_loops="2", wall_generator="arachne", sparse_infill_density="15%", enable_prime_tower="0",
        enable_support="1", support_type="normal(auto)", support_on_build_plate_only="1",
        bridge_no_support="1", brim_type="outer_only", brim_width="2", brim_object_gap="0.1",
    )
    for name, settings in (("machine", machine), ("process", process), ("filament", filament)):
        (work / f"{name}.json").write_text(json.dumps(settings))


def place(work, mesh, name, x=None, y=None):
    part = mesh.copy()
    part.apply_translation(-part.bounds[0])
    if x is None:
        x, y = (256 - part.extents[:2]) / 2
    if x < 0 or y < 0 or np.any(part.extents + [x, y, 0] > [256, 256, 260]):
        raise ValueError(f"Outside the X2D volume: {name}")
    path = work / f"{name}.stl"
    part.export(path)
    saved = trimesh.load_mesh(path)
    if not saved.is_volume or saved.body_count != 1:
        raise ValueError(f"Expected one closed solid: {path}")
    return dict(path=str(path), count=1, filaments=[1], pos_x=[float(x)], pos_y=[float(y)], pos_z=[0.0])


def plate(name, objects):
    return dict(plate_name=name, need_arrange=False, objects=objects)


def on_side(clip):
    turn = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
    return clip.copy().apply_transform(turn)


def clip_check(work, meshes):
    shell, handle = front_samples(meshes)
    upright = meshes[14]
    sideways = on_side(upright)
    objects = []
    for label, pin, x in (("Upright", upright, 62), ("Sideways", sideways, 148)):
        objects.extend([
            place(work, shell, f"{label} - wall", x, 83),
            place(work, handle, f"{label} - handle", x, 107),
            place(work, pin, f"{label} - clip", x + 10, 143),
        ])
    return [plate("Compare clips - two samples", objects)]


def fittings(work, meshes, *, sideways):
    turn = trimesh.transformations.rotation_matrix(np.radians(7.5), [0, 0, 1])
    parts = [
        place(work, meshes[10], "Rear clamp ring"),
        place(work, meshes[4].copy().apply_transform(turn), "Handle", 36, 46),
        place(work, meshes[3].copy().apply_transform(turn), "Top rail", 26, 141),
        place(work, meshes[17], "Inner disc", 52, 51),
        place(work, meshes[5], "Pull loop", 161, 55),
        place(work, meshes[2], "Sight", 154, 173),
        place(work, meshes[1], "Sight pin", 172, 210),
        place(work, meshes[9], "Band connector", 150, 214),
    ]
    for index in range(6):
        x = 60 + (index % 3) * 31
        y = 175 + (index // 3) * 24
        # The six original widths straddle 15.30 mm by less than 0.00001 mm.
        # Sideways this rounds to two different layer counts. Match the trial exactly.
        clip = on_side(meshes[14]) if sideways else meshes[11 + index]
        parts.append(place(work, clip, f"Clip {index + 1}", x, y))
    name = "Use instead of plate 4 - sideways clips" if sideways else "Clamp ring and fittings"
    return plate(name, parts)


def full_build(work, meshes):
    return [
        plate("Front - round opening", [place(work, meshes[6], "Front shell")]),
        plate("Middle", [place(work, meshes[8], "Middle shell")]),
        plate("Rear - wide end", [place(work, meshes[7], "Rear shell")]),
        fittings(work, meshes, sideways=False),
    ]


def export(binary, work, destination, plates):
    layout = work / "plates.json"
    layout.write_text(json.dumps({"plates": plates}))
    command = [
        str(binary), "--datadir", str(work / "studio-data"), "--debug", "2",
        "--orient", "0", "--arrange", "0",
        "--load-settings", f"{work / 'machine.json'};{work / 'process.json'}",
        "--load-filaments", str(work / "filament.json"),
        "--metadata-name", "Designer;LicenseTerms;Description",
        "--metadata-value", f"egordv;CC BY-NC-SA 4.0 {LICENSE};X2D layout and fit study by Codex for Eric. {MODEL}",
        "--load-assemble-list", str(layout), "--export-3mf", str(destination),
    ]
    subprocess.run(command, cwd=work, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, help="Bambu Studio executable")
    parser.add_argument("output", type=Path, help="New output directory")
    args = parser.parse_args()
    binary = args.binary.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    meshes = originals()
    with TemporaryDirectory(dir=output) as directory:
        work = Path(directory)
        profiles(binary.parents[1] / "Resources/profiles/BBL", work)
        export(binary, work, output / "Clip check.3mf", clip_check(work, meshes))
        export(binary, work, output / "Air toy.3mf", full_build(work, meshes))
        alternate = fittings(work, meshes, sideways=True)
        export(binary, work, output / "Plate 4 - sideways clips.3mf", [alternate])


if __name__ == "__main__":
    main()
