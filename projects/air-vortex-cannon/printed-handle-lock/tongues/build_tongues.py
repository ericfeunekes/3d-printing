"""Make the three flanged lock tongues in the original station-local frames, millimetres.

Run with FreeCAD Python and its lib directory on PYTHONPATH:
    python build_tongues.py /path/to/air-vortex-cannon [output_directory]
The project supplies the original adapter and collar STEP files and registered datums.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import FreeCAD as App
import Mesh
import MeshPart
import Part
import numpy as np
from scipy.optimize import minimize

V = App.Vector
POST_WIDTH, POST_DEPTH, POST_CORNER = 13.2, 6.8, 1.6
FLANGE_INSET = 0.20
TOP = 18.4
ROOF_CHAMFER = 2.5
BAR_WIDTH, BAR_LOW, BAR_HIGH = 7.0, 12.0, 15.5
RUNNING_CLEARANCE = 0.5
WINDOW_WIDTH = BAR_WIDTH + 2 * RUNNING_CLEARANCE
WINDOW_LOW, WINDOW_HIGH = BAR_LOW - RUNNING_CLEARANCE, BAR_HIGH + RUNNING_CLEARANCE


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0,y0,z0))


def rounded_prism(shape, radius, axis):
    edges = [edge for edge in shape.Edges if abs(edge.tangentAt(0).dot(axis)) > .99999]
    return shape.makeFillet(radius, edges)


def roof_profile():
    w = POST_WIDTH / 2
    return [(-w, 10.2), (w, 10.2), (w, TOP-ROOF_CHAMFER), (w-ROOF_CHAMFER, TOP),
            (-w+ROOF_CHAMFER, TOP), (-w, TOP-ROOF_CHAMFER)]


def prism_xz(points, y0, y1):
    vertices = [V(x,y0,z) for x,z in points]
    return Part.Face(Part.makePolygon(vertices + vertices[:1])).extrude(V(0,y1-y0,0))


def build(source, addition=None):
    # Diameter 5.8 overlaps the old 5.4 mm bore wall. The two flat ends are flush.
    filled = source.fuse(Part.makeCylinder(2.9, 18., V(0,0,-7.1))).removeSplitter()
    filled.translate(V(0,0,-FLANGE_INSET))
    plan = rounded_prism(box(-POST_WIDTH/2, -POST_DEPTH/2, 10.2,
                             POST_WIDTH/2, POST_DEPTH/2, TOP), POST_CORNER, V(0,0,1))
    stem = plan.common(prism_xz(roof_profile(), -4, 4))
    blank = filled.fuse(stem).removeSplitter()
    if addition is not None:
        blank = blank.fuse(addition).removeSplitter()
    opening = rounded_prism(box(-WINDOW_WIDTH/2, -8, WINDOW_LOW,
                                WINDOW_WIDTH/2, 8, WINDOW_HIGH), RUNNING_CLEARANCE, V(0,1,0))
    result = blank.cut(opening).removeSplitter()
    assert result.isValid() and len(result.Solids) == 1
    return result, stem, opening


def hand_clearance(basis, origin):
    # This convex roof prism contains the rounded tongue extension, including its window.
    # Minimize the gauge of the closed ellipsoid over the whole bounding prism.
    center, radii = np.array([0,-155,110.4]), np.array([32.5,45,32.5])
    def objective(local):
        d = (basis @ local + origin - center) / radii
        return float(d @ d)
    def roof(local):
        return TOP + POST_WIDTH/2 - ROOF_CHAMFER - abs(local[0]) - local[2]
    opt = minimize(objective, [0.,0.,14.], method="SLSQP",
                   bounds=[(-POST_WIDTH/2, POST_WIDTH/2), (-POST_DEPTH/2, POST_DEPTH/2), (10.2, TOP)],
                   constraints=[{'type':'ineq','fun':roof}], tol=1e-12)
    assert opt.success and opt.fun > 1
    gauge = math.sqrt(opt.fun)
    return {"enclosing_prism_minimum_normalized_radius":gauge,
            "separation_lower_bound_mm":min(radii)*(gauge-1),
            "closest_prism_point_local":opt.x.tolist()}


def relief_polygon(basis, origin):
    ring = []
    for i in range(256):
        a = i*2*math.pi/256
        world = np.array([115.1*math.cos(a), 115.1*math.sin(a), 175.])
        ring.append(V(*(basis.T @ (world-origin))))
    return Part.Face(Part.makePolygon(ring + ring[:1])).extrude(V(*(basis.T @ [0,0,130.])))


def rear_contact_pad(basis, origin):
    # Intersect a flange footprint with the exact 256-facet subtraction tool,
    # inset along the mounting normal to the designed 0.20 mm assembly gap.
    footprint = rounded_prism(box(-15,-11,-4.,15,11,.5),4.,V(0,0,1))
    opening = rounded_prism(box(-7.8,-3.9,-5.,7.8,3.9,1.),3.5,V(0,0,1))
    relief = relief_polygon(basis, origin)
    relief.translate(V(0,0,-FLANGE_INSET))
    return footprint.common(relief).cut(opening).removeSplitter()


def native_tree(doc, source, stem, opening, extra):
    def feature(name, shape):
        obj = doc.addObject('Part::Feature', name)
        obj.Shape = shape
        return obj
    def join(name, base, tool):
        obj = doc.addObject('Part::Fuse', name)
        obj.Base, obj.Tool, obj.Refine = base, tool, True
        return obj
    base = feature('StationAdapter', source)
    plug = doc.addObject('Part::Cylinder', 'FillBore')
    plug.Radius, plug.Height = 2.9, 18.
    plug.Placement = App.Placement(V(0,0,-7.1), App.Rotation())
    filled = join('ContinuousKey', base, plug)
    filled.Placement = App.Placement(V(0,0,-FLANGE_INSET),App.Rotation())
    post = feature('ContouredExtension', stem)
    blank = join('TongueBlank', filled, post)
    if extra is not None:
        blank = join('ReliefMatchedBlank', blank, feature('RearConformingLand', extra))
    cutter = feature('RoundedCrossWindow', opening)
    result = doc.addObject('Part::Cut', 'FlangedTongue')
    result.Base, result.Tool, result.Refine = blank, cutter, True
    doc.recompute()
    for obj in doc.Objects:
        obj.Visibility = obj == result
    return result


def relief_bearing(source, opening, basis, origin):
    # Original conical face moved through its designed 0.05 mm local-Z clearance.
    # Exclude the full collar aperture, then subtract exactly the 256-sided ideal cut.
    face, = [f.copy() for f in source.Faces if isinstance(f.Surface, Part.Cone)]
    face.translate(V(0,0,.05))
    bearing = face.cut(opening)
    cut = relief_polygon(basis, origin)
    remaining = bearing.cut(cut)
    def centroid_x(surface):
        return sum(f.Area*f.CenterOfMass.x for f in surface.Faces)/surface.Area
    return {'basis':'Available coincident CAD surface after closing the nominal 0.05 mm normal gap. '
                    'Original flange less collar aperture, then ideal inscribed 256-gon relief at registered Z >=175. '
                    'Actual pressure, print fit, eccentric loading and carrier motion are untested.',
            'before_mm2':bearing.Area, 'after_mm2':remaining.Area,
            'retained_percent':100*remaining.Area/bearing.Area,
            'full_land_centroid_local_x_mm':centroid_x(bearing),
            'remaining_land_centroid_local_x_mm':centroid_x(remaining)}


def check_mesh(path):
    mesh = Mesh.Mesh(str(path))
    assert mesh.isSolid() and mesh.countComponents() == 1 and mesh.Volume > 0
    return {'closed_components':mesh.countComponents(), 'volume_mm3':mesh.Volume, 'facets':mesh.CountFacets}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = args.project
    joints = json.loads((root/'design-c/joints/lower-assembly.json').read_text())['joints']
    registration = json.loads((root/'handle-and-assembly-fit-study/registration/registered.json').read_text())['world_mm_delta_matrices']
    records = []
    for joint in joints:
        site = joint['id']
        doc = App.newDocument(site.replace('-','_'))
        parts = root/'design-c/joints/parts'
        source_path = parts/f'{site}-conforming-keyed-adapter-local.step'
        source = Part.read(str(source_path))
        matrix = np.array(joint['adapter_local_to_assembly'])
        basis = matrix[:3,:3]
        origin = matrix[:3,3] + np.array(registration[f'{site}--conforming-keyed-adapter'])[:3,3]
        extra = rear_contact_pad(basis, origin) if site == 'bottom-rear' else None
        solid, stem, opening_tool = build(source, extra)
        path = args.output/f'{site}-tongue-local'
        solid.exportStep(str(path.with_suffix('.step')))
        mesh = MeshPart.meshFromShape(Shape=solid, LinearDeflection=.012, AngularDeflection=.10, Relative=False)
        mesh.write(str(path.with_suffix('.stl')))
        obj = native_tree(doc, source, stem, opening_tool, extra)
        assert obj.Shape.isValid() and abs(obj.Shape.Volume-solid.Volume)<1e-5
        obj.Label = f'{site} flanged tongue'
        doc.saveAs(str(path.with_suffix('.FCStd')))
        bar = box(-BAR_WIDTH/2, -12, BAR_LOW, BAR_WIDTH/2, 12, BAR_HIGH)
        bar_gap = solid.distToShape(bar)[0]
        assert abs(bar_gap-RUNNING_CLEARANCE) < 1e-6
        # The post's plan stays inside the known rounded key footprint all the way.
        key_envelope = rounded_prism(box(-7.5,-3.7,8,7.5,3.7,21), 3.5, V(0,0,1))
        assert stem.cut(key_envelope).Volume < 1e-7
        step = Part.read(str(path.with_suffix('.step')))
        assert step.isValid() and len(step.Solids)==1 and abs(step.Volume-solid.Volume)<.001
        record = {'station': site, 'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
                  'native_volume_mm3': solid.Volume, 'print_mesh': check_mesh(path.with_suffix('.stl')),
                  'bar_to_tongue_min_gap_mm': bar_gap, 'grip': hand_clearance(basis, origin)}
        if site == 'bottom-rear':
            opening = Part.read(str(parts/f'{site}-collar-opening-tool-local.step'))
            record['old_rear_flange_on_ideal_relief'] = relief_bearing(source, opening, basis, origin)
        records.append(record)
        App.closeDocument(doc.Name)
    (args.output/'tongue-checks.json').write_text(json.dumps(records, indent=2)+'\n')
    print(json.dumps(records, indent=2))

if __name__ == "__main__":
    main()
