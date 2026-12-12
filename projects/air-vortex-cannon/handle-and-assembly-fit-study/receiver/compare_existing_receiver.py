"""Compare unmodified receiver lips, key-tip relief and a wider washer.
python compare_existing_receiver.py PROJECT_ROOT OUTPUT_DIR
"""
import argparse, json
from pathlib import Path

import numpy as np
import trimesh
from shapely import intersection
from shapely.geometry import Point, Polygon, box


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    joints = json.loads((args.project / "design-c/joints/lower-assembly.json").read_text())["joints"]
    handle = trimesh.load_mesh(args.project / "assembly-study/parts/assembled-04.stl")
    results = []
    for joint in joints:
        local = handle.copy()
        local.apply_transform(np.linalg.inv(joint["adapter_local_to_assembly"]))
        triangles = local.triangles
        lower, upper = triangles.min(axis=1), triangles.max(axis=1)
        # Includes all triangles with bounding boxes overlapping the largest
        # evaluated annulus and original upper receiver height range.
        selected = np.all(upper[:, :2] >= -8, axis=1) & np.all(lower[:, :2] <= 8, axis=1)
        selected &= (upper[:, 2]>=9.5) & (lower[:, 2]<=11.7)
        facets = []
        for triangle in triangles[selected]:
            projected = Polygon(triangle[:, :2])
            if projected.area < 1e-10:
                continue
            plane = np.linalg.solve(np.column_stack((triangle[:,:2], np.ones(3))), triangle[:,2])
            facets.append((projected,plane))
        for diameter in [11.3,12.,13.]:
            for offset in [0.,-.44,.44,-1.,1.]:
                center = Point(0,offset)
                ring = center.buffer(diameter/2,quad_segs=256) - center.buffer(2.24,quad_segs=256)
                maxima = []
                patches = []
                for bottom, top in [(-8.,0.),(0.,8.)]:
                    side = ring.intersection(box(-8.,bottom,8.,top))
                    clipped = intersection([p for p,_ in facets],side)
                    heights = []
                    surfaces = []
                    for polygon,(_,plane) in zip(clipped,facets):
                        if polygon.is_empty or polygon.area < 1e-10:
                            continue
                        regions = [polygon] if polygon.geom_type=="Polygon" else polygon.geoms
                        for region in regions:
                            if region.geom_type != "Polygon":
                                continue
                            xy = np.asarray(region.exterior.coords)
                            heights.append(float((xy @ plane[:2] + plane[2]).max()))
                            surfaces.append(region)
                    maxima.append(max(heights))
                results.append({"site":joint["id"],"washer_od_mm":diameter,"washer_offset_y_mm":offset,
                    "two_lip_maxima_z_mm":maxima,"first_lip_to_stock_key_margin_mm":max(maxima)-10.9,
                    "lower_lip_to_stock_key_margin_mm":min(maxima)-10.9,
                    "lower_lip_to_key_shortened_0_32mm_margin_mm":min(maxima)-10.58,
                    "height_difference_between_lips_mm":max(maxima)-min(maxima)})
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output / "existing-receiver-comparison.json").write_text(json.dumps(results,indent=2)+"\n")
    for diameter in [11.3,12.,13.]:
        rows=[r for r in results if r["washer_od_mm"]==diameter]
        for offset in [0.,.44,1.]:
            values=[r for r in rows if abs(r["washer_offset_y_mm"])==offset]
            print(diameter,offset,"min two-lip surplus to current / trimmed key",
                  round(min(r["lower_lip_to_stock_key_margin_mm"] for r in values),4),
                  round(min(r["lower_lip_to_key_shortened_0_32mm_margin_mm"] for r in values),4))

if __name__ == "__main__":
    main()
