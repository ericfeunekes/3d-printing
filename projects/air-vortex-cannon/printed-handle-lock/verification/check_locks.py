"""Check actual triangle solids and motion, in mm. Run with FreeCAD Python,
manifold3d, NumPy, SciPy and trimesh. Supply the project and model directories.
The old study loader reads the GLB mesh transforms. No idealized replacement
for the handle, collars, printed tongues, guides, or moving bar is used.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import manifold3d as m
import numpy as np
import trimesh

EPS_VOLUME = 1e-5
records = []
hashes = {}


def checked(s, label):
    if s.status() != m.Error.NoError:
        raise ValueError(f"{label}: {s.status()}")
    return s


def triangles_to_solid(tri, label):
    v, index = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    mesh = m.Mesh64(np.ascontiguousarray(v, dtype=np.float64),
                    np.ascontiguousarray(index.reshape(-1, 3), dtype=np.uint64))
    s = checked(m.Manifold(mesh), label)
    if s.volume() <= 0:
        raise ValueError(f"{label}: expected a closed, positive volume")
    return s


def checksum(path):
    hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()


def read_solid(path):
    checksum(path)
    if path.suffix.lower() == '.step':
        import Part
        v, f = Part.read(str(path)).tessellate(.025)
        tri = np.array([list(p) for p in v])[np.array(f)]
        # Adjacent analytic faces may emit coordinates differing at roundoff.
        tri = np.round(tri, decimals=8)
    else:
        tri = trimesh.load_mesh(path, process=False).triangles
    return triangles_to_solid(tri, path.name)


def frames_and_scene(project):
    sys.path.insert(0, str(project / 'assembly-access-study'))
    from check_access import load_scene, registered_frame
    study = project / 'handle-and-assembly-fit-study'
    glb = study / 'combined-fit-study.glb'
    dat = project / 'design-c/joints/lower-assembly.json'
    reg = study / 'registration/registered.json'
    for p in (glb, dat, reg):
        checksum(p)
    joints = json.loads(dat.read_text())['joints']
    registration = json.loads(reg.read_text())['world_mm_delta_matrices']
    frames = {j['id']: np.column_stack(registered_frame(
        j, registration, j['id'] + '--conforming-keyed-adapter')) for j in joints}
    obstacles = {name: triangles_to_solid(t, name) for name, (t, _, _)
                 in load_scene(glb).items() if '--' not in name}
    return frames, obstacles


def intersection(a, b):
    return max(0., checked(a ^ b, 'intersection').volume())


def pair(label, a, b, expected='clear', report_gap=True):
    v = intersection(a, b)
    hit = v > EPS_VOLUME
    expected_hit = expected == 'blocked'
    r = dict(test=label, expected=expected, intersection_mm3=round(v, 7),
             passed=(hit == expected_hit))
    if report_gap and not hit:
        r['gap_mm_capped_2'] = round(a.min_gap(b, 2.), 7)
    records.append(r)
    print(json.dumps(r), flush=True)
    return v


def sweep(s, delta):
    """Union initial solid with prisms swept by all forward-facing triangles.
    Every swept point outside the initial solid is covered by at least one such
    prism. This preserves holes and concavities; endpoints are included.
    """
    mesh = checked(s, 'sweep source').to_mesh64()
    tri = mesh.vert_properties[:, :3][mesh.tri_verts]
    delta = np.array(delta, dtype=float)
    proj = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) @ delta
    face = np.uint64([[2, 1, 0], [3, 4, 5], [0, 1, 4], [0, 4, 3],
                      [1, 2, 5], [1, 5, 4], [2, 0, 3], [2, 3, 5]])
    pieces = [s, s.translate(delta)]
    for t in tri[proj > 1e-10]:
        prism = checked(m.Manifold(m.Mesh64(np.vstack([t, t + delta]), face)), 'sweep prism')
        pieces.append(prism)
    result = m.Manifold.batch_boolean(pieces, m.OpType.Add)
    return checked(result, 'swept boundary')


def controls():
    cube = m.Manifold.cube([2, 2, 2])
    swept = sweep(cube, [0, 6, 0])
    if abs(swept.volume() - 32.) > EPS_VOLUME:
        raise ValueError('box reference swept volume')
    probe = m.Manifold.cube([.4, .4, .4], center=True).translate([1, 4, 1])
    pair('control: thin obstruction between disjoint endpoints', swept, probe, 'blocked')
    ring = m.Manifold.cube([8, 2, 8], center=True) - m.Manifold.cube([4, 4, 4], center=True)
    ring_sweep = sweep(ring, [0, 10, 0])
    pair('control: through-hole preserved along translation', ring_sweep,
         m.Manifold.cube([1, 20, 1], center=True))
    pair('control: full containment without intersecting surfaces', cube,
         m.Manifold.cube([.1, .1, .1]).translate([.4, .4, .4]), 'blocked')


def world(local, frame):
    return local.transform(frame)


def join(shapes):
    return checked(m.Manifold.batch_boolean(list(shapes), m.OpType.Add), 'union')


def route_handle_shell(handle, shell, axis, label, start=0., end=100.):
    """Use the 1-Lipschitz distance bound to certify a full straight translation.
    Bound at a midpoint minus maximum displacement to either endpoint is valid
    on the complete interval. Subdivide if necessary; flag unresolved segments.
    """
    intervals = [(start, end)]
    bound = float('inf')
    unresolved = []
    visits = 0
    while intervals:
        a, b = intervals.pop()
        mid = (a + b) / 2
        radius = (b - a) / 2
        moved = handle.translate(axis * mid)
        gap = moved.min_gap(shell, radius + 1.)
        visits += 1
        if gap > radius + 1e-6:
            bound = min(bound, gap - radius)
        elif radius <= .005:
            unresolved.append([a, b, intersection(moved, shell)])
        else:
            intervals.extend([(a, mid), (mid, b)])
        if len(unresolved) >= 4:
            break
    r = dict(test=label, passed=not unresolved, midpoint_evaluations=visits,
             clearance_lower_bound_mm=round(bound, 7) if not unresolved else None,
             unresolved_intervals_mm=unresolved)
    records.append(r)
    print(json.dumps(r), flush=True)


def write_report(path):
    path.write_text(json.dumps({'intersection_threshold_mm3': EPS_VOLUME,
                                'sha256': hashes, 'checks': records}, indent=2) + '\n')


def press_volume(relaxed, pressed, builder):
    # Under the prescribed deformation, every upper-beam point moves only
    # downwards. Each .25 mm Y-slice is bounded by its largest displacement.
    # The builder samples sections on a .5 mm grid; include the next grid
    # point to bound its ruled interpolation as well as its centerline law.
    # The rigid portion and the relaxed endpoint are included exactly.
    from importlib.util import spec_from_file_location, module_from_spec
    checksum(builder)
    spec = spec_from_file_location('checked_model_builder', builder)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    pieces = [relaxed, pressed]
    y_end = relaxed.bounding_box()[4]
    for a in np.arange(mod.ROOT_Y, y_end, .25):
        b = min(a+.25,y_end)
        slab = m.Manifold.cube([20,b-a,10]).translate([-10,a,14.2])
        upper = checked(relaxed ^ slab,'beam slice')
        if upper.is_empty():
            continue
        bound = mod.bent(np.ceil(b*2)/2,mod.ROOT_Y,mod.PRESS_Y,mod.TIP_DROP)
        pieces.append(sweep(upper,[0,0,-bound]))
    return join(pieces)


def check_model(args):
    models = args.models
    frames, obstacles = frames_and_scene(args.project)
    shell_parts = {n:s for n,s in obstacles.items() if n.startswith('c-shell')}
    integrated = models/'integration/exports'
    shell_parts['c-shell-7'] = read_solid(integrated/'rear-collar-relieved-world-mm.stl')
    shells = m.Manifold.compose(list(shell_parts.values()))
    tongues = {n:read_solid(models/'tongues'/f'{n}-tongue-local.stl') for n in frames}
    tongue_world = {n:world(t, frames[n]) for n,t in tongues.items()}
    # With the rear clamp, membrane, upper rail, and handle off, enter from
    # the wide rear opening, then move straight outward through the openings.
    axis = frames['bottom-front'][:,2]
    if not all(np.allclose(a[:,2], axis) for a in frames.values()):
        raise ValueError('handle approach requires parallel station axes')
    rear_limit = max(s.bounding_box()[5] for s in shell_parts.values()) + 5.
    if args.stage == 'tongue':
        handle = obstacles['stock-4']
        for n, t in tongues.items():
            f = frames[n]
            axial = world(sweep(t, [0,0,-35]), f)
            pair(n+' tongue 35 mm radial installation through assembled shell', axial, shells)
            start = tongue_world[n].translate(-35*axis)
            travel = rear_limit - start.bounding_box()[2]
            entry = sweep(start, [0,0,travel])
            pair(n+' tongue entire entry from rear opening', entry, shells)
            pair(n+' entire stock handle 100 mm approach over tongue',
                 world(sweep(t,[0,0,-100]),f), handle)
            pair(n+' seated tongue against shell', tongue_world[n], shells)
        return

    path = models/'parts/exports'
    gn, gp, gi, sr, sp = [read_solid(path/(k+'.stl')) for k in
                           ['guide_negative','guide_positive','guide_positive_install',
                            'slider_relaxed','slider_pressed']]
    gids = join([gn,gp])
    installg = join([gn,gi])
    if args.stage == 'latch':
        pair('relaxed lock (zero stroke) with guides', sr, gids)
        pair('fully pressed at zero stroke with guides', sp, gids)
        pair('unpressed slider resists 1 mm release stroke', sr.translate([0,1,0]), gids, 'blocked')
        pair('unpressed slider resists 1 mm closing overtravel', sr.translate([0,-1,0]), gids, 'blocked')
        pair('pressed slider full first 6 mm release stroke', sweep(sp,[0,6,0]), gids)
        pair('relaxed slider remaining 10 mm open stroke', sweep(sr.translate([0,6,0]),[0,10,0]), gids)
        pair('open 1 mm beyond keeper', sr.translate([0,17,0]), gids, 'blocked')
        pair('relaxed slider entry from +80 mm to +20 mm', sweep(sr.translate([0,20,0]),[0,60,0]), gids)
        pair('resting keeper blocks initial insertion without flex', sr.translate([0,17.5,0]), gids,'blocked')
        pair('keeper displaced, +20 to +16 initial insertion', sweep(sr.translate([0,16,0]),[0,4,0]), installg)
        pair('closed bar retained by front tongue roof on 1 mm withdrawal', sr.translate([0,0,1]),
             tongues['bottom-front'], 'blocked')
        for n, f in frames.items():
            t = tongues[n]
            for title, shape in [('seated bar',sr), ('open bar',sr.translate([0,16,0])),
                                 ('first 6 mm release',sweep(sp,[0,6,0])),
                                 ('remaining release',sweep(sr.translate([0,6,0]),[0,10,0]))]:
                pair(n+' tongue vs '+title,t,shape)
            for k, shape in [('negative guide foot',gn),('positive guide foot',gp)]:
                pair(n+' '+k+' enters original handle material for union',world(shape,f),
                     obstacles['stock-4'],'blocked')
                pair(n+' tongue vs '+k, t,shape)
            # Test the displaced keeper material, excluding the static guide
            # foot intentionally fused into the handle.
            moved_keeper = world(gi-gp, f)
            pair(n+' initial keeper flex envelope endpoint vs stock handle',moved_keeper,obstacles['stock-4'])
            pair(n+' initial keeper flex envelope endpoint vs shells',moved_keeper,shells)
            move = world(sweep(sr.translate([0,16,0]),[0,64,0]), f)
            pair(n+' full incoming slider vs existing remote handle geometry',move,obstacles['stock-4'])
            pair(n+' full incoming slider vs shell geometry',move,shells)
        return

    handle = read_solid(integrated/'handle-with-guides-world-mm.stl')
    open_bar = sr.translate([0,16,0])
    deformation = press_volume(sr,sp,models/'parts/make_latch.py')
    open_assy = join([handle]+[world(open_bar, f) for f in frames.values()])
    for n, f in frames.items():
        for stroke in (0,6):
            pair(n+f' full deformation bound, at slider stroke {stroke} mm vs fused handle',
                 world(deformation.translate([0,stroke,0]),f),handle)
        pair(n+' actual fused handle+open sliders 100 mm approach over tongue',
             world(sweep(tongues[n],[0,0,-100]),f),open_assy)
        pair(n+' closed slider vs fused handle',world(sr,f),handle)
        pair(n+' open slider vs fused handle',world(open_bar,f),handle)
        pair(n+' pressed 0–6 continuous sweep vs fused handle',world(sweep(sp,[0,6,0]),f),handle)
        pair(n+' relaxed 6–16 continuous sweep vs fused handle',
             world(sweep(sr.translate([0,6,0]),[0,10,0]),f),handle)
        pair(n+' unpressed release stopped within 1 mm in fused handle',world(sr.translate([0,1,0]),f),
             handle,'blocked')
        pair(n+' keeper stops extraction beyond 16 mm in fused handle',world(sr.translate([0,17,0]),f),
             handle,'blocked')
        pair(n+' locked handle-withdrawal 1 mm blocked by tongue',world(sr.translate([0,0,1]),f),
             tongue_world[n],'blocked')
        pair(n+' bar slides toward tongue but blocks with handle 2 mm short of seating',
             world(sr.translate([0,0,2]),f),tongue_world[n],'blocked')
    # Seat the handle on the bench, install one tongue, then close its slider.
    # This avoids temporarily supporting all three loose tongues at once.
    installed = []
    nonhandle_rigid = [s for n,s in obstacles.items() if n.startswith('stock-') and n!='stock-4']
    for n, f in frames.items():
        station_bars = [world(sr if k in installed else open_bar, frame)
                        for k, frame in frames.items()]
        companions = join([handle, *station_bars, *[tongue_world[k] for k in installed],
                           *nonhandle_rigid])
        t = tongues[n]
        insertion = world(sweep(t, [0,0,-35]), f)
        start = tongue_world[n].translate(-35*axis)
        axial = sweep(start, [0,0,rear_limit-start.bounding_box()[2]])
        pair(n+' bench handle-first: insert from rear past hardware already fitted', axial, companions)
        pair(n+' bench handle-first: place tongue past hardware already fitted', insertion, companions)
        pair(n+' bench handle-first: seat flange on nested shells', insertion, shells)
        for title, shifted in [('first 6 mm pressed',sweep(sp,[0,6,0])),
                               ('next 10 mm relaxed',sweep(sr.translate([0,6,0]),[0,10,0]))]:
            pair(n+' sliding bar: '+title+' vs fixed body/other stations',
                 world(shifted,f),
                 join([*nonhandle_rigid,shells,*tongue_world.values(),
                       *[world(sr,other) for k,other in frames.items() if k!=n]]))
        pair(n+' slider can close when 8 mm outside tongue (false lock control)',
             world(sr.translate([0,0,8]),f),tongue_world[n],'clear')
        installed.append(n)
    for k, shell in shell_parts.items():
        route_handle_shell(open_assy, shell, axis, k+' entire open handle approach, 100 mm')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('project', type=Path)
    p.add_argument('models', type=Path)
    p.add_argument('stage', choices=['controls', 'tongue', 'latch', 'assembled'])
    p.add_argument('--report', type=Path, required=True)
    args = p.parse_args()
    controls()
    if args.stage != 'controls':
        check_model(args)
    write_report(args.report)
    return int(any(not r['passed'] for r in records))


if __name__ == '__main__':
    sys.exit(main())
