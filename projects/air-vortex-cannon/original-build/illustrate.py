"""Draw the parts map, shell fit and clip section using the same millimetre meshes as the build."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import shapely
import trimesh

import prepare


INK = "#17354A"
BODY = "#218887"
CLIP = "#E58033"
PAPER = "#FAF8F2"
FONT = Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
SCALE = 2


def caption(draw, xy, text, size=25, anchor="mm"):
    font = ImageFont.truetype(str(FONT), size * SCALE)
    draw.text(tuple(v * SCALE for v in xy), text, font=font, anchor=anchor, fill=INK)


def section(meshes, output):
    assembly = json.loads((prepare.PROJECT / "assembly-study/core-assembly.json").read_text())
    joint = next(item for item in assembly["joints"] if item["id"] == "bottom-front")
    frame = np.linalg.inv(joint["pin_local_to_assembly"])
    parts = []
    for index, colour in [(6, BODY), (4, INK), (14, CLIP)]:
        transform = frame @ assembly["source_transforms"][str(index)]
        mesh = meshes[index].copy().apply_transform(transform)
        segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, 0.0005, 0])
        edges = shapely.linestrings(segments[:, :, [0, 2]].round(5))
        section_box = shapely.box(-23, -1, 18, 14)
        for polygon in shapely.get_parts(shapely.polygonize(edges)):
            cut = shapely.intersection(polygon, section_box)
            if cut.area > 0:
                parts.append((index, colour, np.asarray(cut.exterior.coords)))

    canvas = Image.new("RGB", (1280 * SCALE, 510 * SCALE), PAPER)
    draw = ImageDraw.Draw(canvas)
    for centre, raised in [(337, True), (973, False)]:
        caption(draw, (centre - 30, 42), "Push from inside" if raised else "Check both arms", 32)
        for index, colour, points in parts:
            offset = -13 if raised and index == 14 else 0
            origin = [centre, 247 if raised else 165]
            scale = 11 if raised else 13
            vertices = (points + [0, offset]) * scale + origin
            draw.polygon([tuple(row) for row in vertices * SCALE], fill=colour)
    draw.line((640 * SCALE, 22 * SCALE, 640 * SCALE, 425 * SCALE), fill="#D3D9D8", width=3)
    for offset in (-1, 1):
        pos = (337 + 16 * 11 * offset) * SCALE
        draw.line((pos, 158 * SCALE, pos, 218 * SCALE), fill=CLIP, width=9)
        draw.polygon([(pos - 15, 208 * SCALE), (pos + 15, 208 * SCALE), (pos, 228 * SCALE)], fill=CLIP)
    caption(draw, (943, 119), "Broad head inside", 23)
    caption(draw, (943, 393), "Split ends in the recess", 23)
    for centre, colour, text in [(392, CLIP, "Clip"), (580, BODY, "Shell"), (792, INK, "Handle")]:
        draw.ellipse(((centre-14)*SCALE,456*SCALE,(centre+14)*SCALE,484*SCALE), fill=colour)
        caption(draw, (centre+26,470), text, 24, "lm")
    canvas.resize((1280, 510), Image.Resampling.LANCZOS).save(output / "clip.png")


def map_plate(meshes, output):
    canvas = Image.new("RGB", (1360 * SCALE, 830 * SCALE), PAPER)
    draw = ImageDraw.Draw(canvas)
    with TemporaryDirectory(dir=output) as temporary:
        plate = prepare.fittings(Path(temporary), meshes, sideways=False)
        for item in plate["objects"]:
            name = Path(item["path"]).stem
            mesh = trimesh.load_mesh(item["path"])
            mesh.apply_translation([item["pos_x"][0], item["pos_y"][0], 0])
            vertices, faces = mesh.vertices, mesh.faces
            visible = np.where(mesh.face_normals[:, 2] > 0)[0]
            colour = CLIP if name.startswith("Clip ") else INK if name.startswith(("Handle", "Top rail")) else BODY
            base = np.array(list(bytes.fromhex(colour[1:])))
            pixels = ((vertices[:, :2] - 128) * [3.17, -3.17] + [680, 415]) * SCALE
            light = np.clip(.82 + .45 * (mesh.face_normals @ [-.4, .6, .68]), .5, 1.2)
            colours = (light[:, None] * base).astype(int)
            for face in visible[np.argsort(mesh.triangles_center[visible, 2])]:
                draw.polygon([tuple(point) for point in pixels[faces[face]]], fill=tuple(colours[face]))

    labels = [
        ("Six clips", 0, 150, 73, 205), ("Top rail", 0, 315, 39, 152),
        ("Inner disc", 0, 610, 61, 72), ("Band connector", 0, 52, 157, 216),
        ("Sight pin", 1, 122, 174, 219), ("Sight", 1, 230, 202, 188),
        ("Handle", 1, 439, 208, 122), ("Pull loop", 1, 603, 198, 78),
        ("Rear clamp ring", 1, 749, 206, 35),
    ]
    for label, right, line_y, target_x, target_y in labels:
        x = 680 + (target_x - 128) * 3.17
        y = 415 - (target_y - 128) * 3.17
        start, corner = (1106, 1070) if right else (254, 290)
        caption(draw, (1120 if right else 240, line_y), label, 25, "lm" if right else "rm")
        line = [(start * SCALE, line_y * SCALE), (corner * SCALE, line_y * SCALE), (x * SCALE, y * SCALE)]
        draw.line(line, fill=PAPER, width=8)
        draw.line(line, fill=INK, width=3)
        draw.ellipse(((x-5)*SCALE,(y-5)*SCALE,(x+5)*SCALE,(y+5)*SCALE),fill=INK,outline=PAPER,width=3)
    canvas.resize((1360, 830), Image.Resampling.LANCZOS).save(output / "fittings.png")


def fit_guide(meshes, output):
    """Show the open-back dry fit and both rails in the stock assembly."""
    assembly = json.loads((prepare.PROJECT / "assembly-study/full-stock-assembly.json").read_text())
    pose = assembly["source_to_assembly"]
    solids = {k: meshes[k].copy().apply_transform(pose[str(k)]) for k in (3, 4, 6, 7, 8)}
    canvas = Image.new("RGB", (1440 * SCALE, 748 * SCALE), PAPER)
    draw = ImageDraw.Draw(canvas)
    colours = {3: INK, 4: INK, 6: "#69BEB2", 8: "#2D9992", 7: "#23667C"}

    def project(parts, centre, origin, zoom, angle, elevation):
        # Orthographic projection. Assembly +Z points from the mouth to the bag.
        a, b = np.radians([angle, elevation])
        right = np.array([-np.sin(a), 0, np.cos(a)])
        view = np.array([np.cos(b)*np.cos(a), np.sin(b), np.cos(b)*np.sin(a)])
        basis = np.array([right, np.cross(view, right), view]).T
        faces, depths, fills = [], [], []
        for k in parts:
            solid = solids[k]
            normals = solid.face_normals @ basis
            visible = normals[:, 2] > 0
            xyz = (solid.vertices - origin) @ basis
            pixels = ((xyz[:, :2] * zoom + centre) * SCALE).round().astype(int)
            indices = solid.faces[visible]
            base = np.array(list(bytes.fromhex(colours[k][1:])))
            intensity = np.clip(.72 + normals[visible] @ [-.24, -.44, .24], .45, 1.32)
            fills.append((intensity[:, None] * base).clip(0, 255).astype(int))
            faces.append(pixels[indices])
            depths.append(xyz[indices, 2].mean(axis=1))
        triangles = np.concatenate(faces)
        rgb = np.concatenate(fills)
        for idx in np.argsort(np.concatenate(depths)):
            draw.polygon([tuple(pt) for pt in triangles[idx]], fill=tuple(rgb[idx]))

    def line(points, colour, width):
        draw.line([(x*SCALE, y*SCALE) for x,y in points], fill=colour, width=width*SCALE)

    line([(720, 30), (720, 718)], "#D3D9D8", 2)
    caption(draw, (360, 51), "Dry-fit the shells", 34)
    caption(draw, (360, 96), "Slide the middle in narrow end first", 24)
    project([7], [176, 370], [0, 0, 215], 1.56, 28, 8)
    project([8], [549, 370], [0, 0, 129], 1.56, 28, 8)
    line([(443, 377), (262, 364)], PAPER, 15)
    line([(443, 377), (258, 364)], CLIP, 8)
    draw.polygon([(x*SCALE,y*SCALE) for x,y in [(240,363),(273,348),(271,382)]], fill=CLIP)
    caption(draw, (176, 610), "Rear shell", 26)
    caption(draw, (549, 610), "Middle shell", 26)
    caption(draw, (360, 682), "The front follows through the same open back.", 23)
    caption(draw, (1080, 51), "Align the handle and top rail", 34)
    caption(draw, (1080, 96), "The two closer slots go toward the bag", 24)
    project([6, 8, 7, 4, 3], [1080, 348], [0, 0, 130], 1.54, -12, 0)
    for joint in assembly["joints"]:
        _, y, z = joint["inner_surface_center_mm"]
        x = (1080 + (z - 130) * 1.54 * np.cos(np.radians(12))) * SCALE
        y = (348 - (y + np.sign(y)*7) * 1.54) * SCALE
        radius = 9 * SCALE
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=CLIP, outline=PAPER, width=2*SCALE)
    caption(draw, (824, 351), "Front", 23, "rm")
    caption(draw, (1339, 351), "Bag", 23, "lm")
    line([(1177, 550), (1221, 586), (1340, 586)], INK, 2)
    caption(draw, (1280, 614), "First handle clip", 23)
    caption(draw, (1080, 682), "Leave the clips out during the dry fit.", 23)
    canvas.resize((1440, 748), Image.Resampling.LANCZOS).save(output / "fit.png")


if __name__ == "__main__":
    directory = Path.cwd()
    stock = prepare.originals()
    section(stock, directory)
    map_plate(stock, directory)
    fit_guide(stock, directory)
