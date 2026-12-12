"""Sample actual Revision C interfaces. Python 3 standard library, dimensions mm.

Run python fit.py <air-vortex-cannon project root>. Results on standard output.
Signed gap > 0 denotes clearance. All error terms are scenarios, not X2D accuracy.
"""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

root = Path(sys.argv[1])
source = root / "source" / "egordv"
hashes = {}


def triangles(path):
    data = path.read_bytes()
    hashes[str(path.relative_to(root))] = hashlib.sha256(data).hexdigest()
    assert len(data) == 84 + 50 * struct.unpack_from('<I', data, 80)[0]
    return [[rec[3:6], rec[6:9], rec[9:12]]
            for rec in struct.iter_unpack('<12fH', data[84:])]


def slice_triangles(mesh, which, plane):
    """2-D section by direct edge intersection; avoid vertex planes for queries."""
    indices = [i for i in range(3) if i != which]
    segs = []
    for vertices in mesh:
        hits = []
        for a, b in zip(vertices, (vertices[1], vertices[2], vertices[0])):
            if (a[which] < plane) != (b[which] < plane):
                t = (plane-a[which]) / (b[which]-a[which])
                hits.append(tuple(a[k]+t*(b[k]-a[k]) for k in indices))
        if len(hits) == 2:
            segs.append(hits)
    return segs


def crossings(segments, x):
    return sorted(a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0])
                  for a,b in segments if (a[0] < x) != (b[0] < x))


def radial_profile(mesh, center, angle):
    # Coordinates of each triangle relative to (plane normal, axial, radial).
    theta = math.radians(angle)
    cs, sn = math.cos(theta), math.sin(theta)
    x0, y0 = center
    def project(vertex):
        x, y, z = vertex
        return ((y-y0)*cs-(x-x0)*sn, z, (x-x0)*cs+(y-y0)*sn)
    projected = (list(map(project, tri)) for tri in mesh)
    return [(a,b) for a,b in slice_triangles(projected, 0, 0.0)
            if max(a[1], b[1]) > 0]


def positive_radii(profile, z):
    return [r for r in crossings(profile, z) if r > 0]


def limits(values):
    return [round(min(values),6), round(max(values),6)]


ring = triangles(next(source.glob('obj_10_*')))
shell = triangles(root / 'design-c/joints/reinforced-shells/lower-only-shell-7-assembled.stl')
lip_z = 259.8896408
rim_limits = []
bore = []
for angle in range(0, 360, 10):
    shell_profile = radial_profile(shell, (0,0), angle+.113)
    # Rear clamp source +Y points to canonical -Y.
    ring_profile = radial_profile(ring, (435.1999817,127.9999962), -(angle+.113))
    for depth in [.011, .301, .901, 1.601]:
        shell_inner = min(positive_radii(shell_profile, lip_z-depth))
        ring_outer = max(positive_radii(ring_profile, 2+depth))
        bore.append(shell_inner)
        rim_limits.append(shell_inner-ring_outer)
bead_r = max(math.hypot(x-435.1999817, y-127.9999962)
             for tri in ring for x,y,z in tri if z > 2.001)
bare_gap = min(rim_limits)
bore_r = min(bore)
film_sets = sorted({round(thickness*plies,5) for thickness in (.015,.025,.050)
                    for plies in (1,2,4)})
rim = []
for t in (.015, .025, .050):
    for plies in (1,2,4):
        film = t*plies
        # Exact concentric circle kinematics under immobile opposite member.
        mismatch = bead_r + film - bore_r
        rim.append(dict(ply_mm=t, plies=plies, gap_by_relative_radial_error_mm={
            str(error):round(bare_gap-film-error,5) for error in (-.10,0,.10)},
            concentric_bead_overlap_if_film_on_lip_mm=round(mismatch,5),
            full_bead_circumference_contraction_pct=round(100*mismatch/bead_r,4),
            full_bore_circumference_expansion_pct=round(100*mismatch/bore_r,4)))
male = triangles(next(source.glob('obj_17_*')))
cap = triangles(next(source.glob('obj_5_*')))
# Film separates flange faces axially. Compute directed male radial overlap while
# a cap surface is actually present at that same depth and azimuth. The optional
# radial wrap case requires a *second* surface of film running along the bore.
sampled_profiles = []
for angle in range(0,360,10):
    sampled_profiles.append((
        angle+.173,
        radial_profile(male, (466.3531494,87.8349037), angle+.173),
        radial_profile(cap, (509.6119995,78.9592590), angle+.173)))
center = []
for axial_gap in sorted(set([0,.05]+film_sets)):
    largest = (-math.inf,None,None)
    crown = (-math.inf,None,None)
    chamfers = {size:-math.inf for size in (.25,.40,.50)}
    for angle, male_profile, cap_profile in sampled_profiles:
        # Use near-face sections plus a 0.05-mm grid axially, both sides of
        # the root fillet, and up to the 6.55-mm male projection.
        depths = [axial_gap+.0002, axial_gap+.001, axial_gap+.01]
        depths += [(i+.023)*.05 for i in range(132) if (i+.023)*.05>axial_gap]
        for depth in depths:
            m = positive_radii(male_profile,5+depth)
            c = positive_radii(cap_profile,depth-axial_gap)
            if m and c:
                radial_interference = min(max(m),max(c))-min(c)
                probe = (radial_interference,depth,angle)
                largest = max(largest,probe)
                for size in chamfers:
                    # Analytic subtraction of a concentric 45-degree cone in
                    # the cap entrance, radius 7+size at the entrance face.
                    cap_depth = depth-axial_gap
                    new_bore = max(min(c),7+size-cap_depth) if cap_depth < size else min(c)
                    after = min(max(m),max(c))-new_bore
                    chamfers[size] = max(chamfers[size],after)
                if depth > 3.0:
                    crown = max(crown,probe)
    center.append(dict(axial_film_stack_mm=axial_gap,
        worst_sampled_overlap_mm=round(largest[0],5),
        peak_overlap_by_hypothetical_45deg_cap_entrance_chamfer_mm={
            str(size):round(value,5) for size,value in chamfers.items()},
        male_height_of_worst_mm=round(largest[1],5),
        worst_azimuth_deg=largest[2],
        worst_above_3mm_height_mm=round(crown[0],5),
        projection_remaining_beyond_cap_entrance_mm=round(6.55-axial_gap,5),
        extra_radial_film_if_wrapped_on_snap_mm=axial_gap,
        sampled_overlap_with_equal_radial_film_mm=round(largest[0]+axial_gap,5)))
clip = triangles(next(source.glob('obj_9_*')))
gate = []
for z in [.12,.51,1.501,2.49,2.88]:
    section = slice_triangles(clip,2,z)
    # Width along source Y, between the opposing faces in the overlapping
    # gate region. This is a sampled directional opening, not a global minimum.
    widths = []
    for i in range(571):
        x = 356.4 + .01*i
        y = crossings(section,x)
        if len(y) == 6:
            widths.append((y[4]-y[3],x))
    gap,x = min(widths)
    gate.append(dict(z_mm=z, min_sampled_Y_opening_mm=round(gap,5),
                     x_mm=round(x,4), residual_by_Y_growth_per_face_mm={
                         str(e):round(gap-2*e,5) for e in (0,.05,.10,.15,.20)}))

print(json.dumps(dict(units='mm', source_sha256=hashes,
    sampling='Rim and centre 36 azimuths at 10-degree spacing; centre axial step 0.05 mm plus near-face probes. Clip directional sample step 0.01 mm. All rigid nominal geometry.',
    assumed_film='15, 25, 50 micrometres per local ply; 1, 2, 4 plies. No measured bag. Thickness range informed by https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=celex%3A32015L0720',
    bare_rim_radial_gap_mm=limits(rim_limits),lip_radius_mm=limits(bore),maximum_bead_radius_mm=round(bead_r,6),
    rim= rim,centre=center,clip_gate=gate,interpretation=[
        'Seated radial surplus is a wrinkling/fit budget only. It does not determine slip, seal or pull-off force. Friction, pressure and film edge geometry are unknown.',
        'Two limiting concentric insertion conditions: bead contracts with rigid shell, or shell expands with rigid bead. Actual shared deflection/tilt/ovalization changes local strain and force.',
        'Positive centre overlap is directional radial accommodation by the flexible assembly. Film-face gap and optional bore wrapping are separate assumptions; no film stress or snap load computed.',
        'Clip closure model applies symmetric source-Y surface growth. A negative residual predicts local geometric bridging at this sample under that bias; orientation-specific process effects, gate stiffness, real band routing and abrasion are unmeasured.'
    ]),indent=2))
