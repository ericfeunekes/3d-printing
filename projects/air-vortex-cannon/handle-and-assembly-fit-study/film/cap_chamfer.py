"""Construct and check the optional 0.50 x 45-degree cap entrance relief.

python cap_chamfer.py PROJECT_ROOT OUTPUT_DIR
Requires NumPy and Manifold3D. Exports binary STL in stock rest assembly mm.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np
from manifold3d import Manifold, Mesh

root, out = map(Path, sys.argv[1:3])
source = root / 'source' / 'egordv'
poses = json.loads((root/'assembly-study/full-stock-assembly.json').read_text())['source_to_assembly']
dtype = np.dtype([('normal','<f4',3), ('pts','<f4',(3,3)), ('attribute','<u2')])
sources = {n:next(source.glob(f'obj_{n}_*')) for n in (5,17)}


def solid(path):
    data = np.fromfile(path, dtype=dtype, offset=84)['pts']
    v, idx = np.unique(data.reshape(-1,3), axis=0, return_inverse=True)
    obj = Manifold(Mesh(np.ascontiguousarray(v), np.ascontiguousarray(idx.reshape(-1,3),dtype=np.uint32)))
    assert obj.status().name=='NoError' and obj.volume() > 0, (path, obj.status())
    return obj


def measure(obj):
    assert obj.status().name=='NoError', obj.status()
    return {'volume_mm3':obj.volume(),'bounds_mm':obj.bounding_box() if not obj.is_empty() else None}


def export(obj, path):
    mesh = obj.to_mesh()
    pts = np.asarray(mesh.vert_properties)[:,:3][np.asarray(mesh.tri_verts)]
    data=np.zeros(len(pts),dtype=dtype)
    data['pts']=pts
    norms=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
    length=np.linalg.norm(norms,axis=1)
    valid=length>0
    data['normal'][valid]=norms[valid]/length[valid,None]
    with path.open('wb') as f:
        f.write(b'Air-vortex centre cap entrance relief, stock rest world mm'.ljust(80,b'\x00'))
        f.write(struct.pack('<I',len(data)))
        f.write(data.tobytes())


def posed(n):
    return solid(sources[n]).transform(np.asarray(poses[str(n)])[:3,:])


cap, male = posed(5), posed(17)
# Male flange plane source Z5; cap base plane source Z0. Transforms are
# translations and keep source positive Z pointing rearward.
face_z = poses['5'][2][3]
male_face_z = poses['17'][2][3] + 5
face_gap = face_z-male_face_z
assert abs(face_gap-.05)<1e-6
# The stock cylinder bore radius is about 7.00 mm. Extend the cutter back
# into free space (-.10 mm) so its bottom is never cap-coplanar.
cutter = Manifold.cylinder(.60,7.60,7.00,360).translate((0,0,face_z-.10))
changed = cap-cutter
assert changed.status().name=='NoError' and len(changed.decompose())==1
out.mkdir(parents=True,exist_ok=True)
stl=out/'centre-cap-0p50x45-rest-world-mm.stl'
export(changed,stl)
checked=solid(stl)
assert len(checked.decompose())==1 and checked.genus()==cap.genus()
# Compare in-memory Boolean candidate vs original: cutter location/locality.
removed=cap^cutter
above=removed.trim_by_plane((0,0,1),face_z+.500001)
assert above.is_empty() or above.volume()<1e-9
# Bound world STL rounding separately above the edit.
high_original=cap.trim_by_plane((0,0,1),face_z+.501)
high_export=checked.trim_by_plane((0,0,1),face_z+.501)
far_added=high_export-high_original
far_removed=high_original-high_export
# Move cap rearward from seated pose (male stays fixed). Volumes of strict
# rigid intersection are interference indicators; no strain/friction solution.
pull=[]
for offset in (0,.05,.10,.20,.30,.5,.75,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,6.5,7):
    delta=(0,0,offset)
    stock_hit=cap.translate(delta)^male
    hit=checked.translate(delta)^male
    upper=hit.trim_by_plane((0,0,1),face_z+offset+.501) if not hit.is_empty() else hit
    pull.append({'cap_axial_offset_from_seated_mm':offset, 'stock_overlap_mm3':measure(stock_hit)['volume_mm3'],
                 'candidate_overlap_mm3':measure(hit)['volume_mm3'],
                 'candidate_overlap_above_relief_zone_mm3':measure(upper)['volume_mm3']})
j={'nominal_face_gap_mm':face_gap,'cap_base_assembly_z_mm':face_z,'source_geometry':{
    str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources.values()},
    'pose_record':'assembly-study/full-stock-assembly.json#source_to_assembly',
    'export_file':stl.name,'export_sha256':hashlib.sha256(stl.read_bytes()).hexdigest(),
    'closed_export_manifold':checked.status().name,'components':len(checked.decompose()),
    'cutter_ends_at_z_mm':face_z+.50,
    'stock_and_export_genus':[cap.genus(),checked.genus()],'triangles_export':checked.num_tri(),
    'measured_removed_solid':measure(removed),'volume_added_above_cutter_by_export_mm3':measure(far_added)['volume_mm3'],
    'volume_removed_above_cutter_by_export_mm3':measure(far_removed)['volume_mm3'],
    'original_volume_mm3':cap.volume(),'roundtrip_volume_mm3':checked.volume(),'return_stroke':pull,
    'scope':'Straight concentric separation at sampled offsets, rigid triangles and fixed nominal rest pose. Interference on withdrawal records a geometric catch. It does not establish force, viable flexure, film retention or printed durability.'}
assert pull[0]['candidate_overlap_mm3'] < .025 and pull[0]['stock_overlap_mm3'] > 1
sample_at_1p5 = next(row for row in pull if row['cap_axial_offset_from_seated_mm'] == 1.5)
assert sample_at_1p5['candidate_overlap_above_relief_zone_mm3'] > 7.6
assert pull[-1]['candidate_overlap_mm3'] == 0
(out/'cap-chamfer.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps({k:v for k,v in j.items() if k!='return_stroke'},indent=2))
print(pull)
