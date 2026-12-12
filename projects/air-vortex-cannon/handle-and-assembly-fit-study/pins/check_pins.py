"""Read-only candidate checks. Units mm, inputs are the selected Revision C assembly."""
from pathlib import Path
import json, argparse, struct, hashlib
import numpy as np
import trimesh, manifold3d as mf
parser=argparse.ArgumentParser()
parser.add_argument("root",type=Path)
parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parent)
args=parser.parse_args()
R=args.root.resolve()
out=args.output
P=json.loads((R/'assembly-study/full-stock-assembly.json').read_text())
C=json.loads((R/'design-c/joints/lower-assembly.json').read_text())
def as_man(mesh):
    xyz,ix=np.unique(mesh.vertices,axis=0,return_inverse=True)
    result=mf.Manifold(mf.Mesh64(np.ascontiguousarray(xyz),np.ascontiguousarray(ix[mesh.faces],dtype=np.uint64)))
    assert str(result.status())=='Error.NoError'
    return result
def load(path):
    return as_man(trimesh.load_mesh(path,process=False))
def stock(i):
    original=next((R/'source/egordv').glob(f'obj_{i}_*.stl'))
    return load(original).transform(np.array(P['source_to_assembly'][str(i)])[:3])
def write_mesh(m,path):
    a=m.to_mesh64()
    trimesh.Trimesh(a.vert_properties[:,:3],a.tri_verts,process=False).export(path)
def write(name,obj):
    (out/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def intersect(a,b):return max(0.,(a^b).volume())
def pose_axle(m,angle,reverse,shift,offset=(0,0)):
    m=m.rotate((angle,0,0))
    if reverse:m=m.rotate((0,0,180))
    return m.translate(((-1 if reverse else 1)*shift,*offset))
def axle_checks():
    hinge=np.asarray(P['hinge_world_mm'])
    box=mf.Manifold.cube((22,13,13),center=True)
    rail=stock(3).translate(-hinge)^box
    ear=stock(2).translate(-hinge)^box
    pin=stock(1).translate(-hinge)
    head=pin.trim_by_plane((-1,0,0),4.5)
    end=pin.trim_by_plane((1,0,0),5.0)
    rows=[]
    for angle in range(0,180,5):
        for reverse in (False,True):
            h=pose_axle(head,angle,reverse,0)
            a=pose_axle(pin,angle,reverse,0)
            row=dict(degrees=angle,reverse=reverse,head_fork_mm3=intersect(h,rail),whole_fork_mm3=intersect(a,rail),whole_ear_mm3=intersect(a,ear))
            rows.append(row)
    print('axle candidates',sorted(rows,key=lambda r:r['whole_fork_mm3'])[:5],flush=True)
    write('axle-sweep.json',rows)
    return hinge,rail,ear,pin,head
def hardware():
    path=R/'design-c/presentation/selected-rest.glb'
    s=trimesh.load_scene(path)
    nodes=list(s.graph.nodes_geometry)
    found={}
    for joint in ['bottom-front','bottom-middle','bottom-rear']:
        d={}
        for e in C['components']:
            if e['joint']!=joint or e['manufactured_here'] or e['name']=='continuous-collar-reference':continue
            name=e['name']; node=f'{joint}--{name}'
            T,key=s.graph[node]; glb=s.geometry[key].copy(); glb.apply_transform(T); glb.apply_scale(1000)
            native=trimesh.load_mesh(R/e['path'])
            d[name]=dict(node=node,triangles_glb=len(glb.faces),triangles_assembled_stl=len(native.faces),max_bounds_delta_mm=float(np.abs(glb.bounds-native.bounds).max()))
        found[joint]=d
    local=load(R/'design-c/joints/parts/shoulder-bolt-reference.stl')
    per_z={}
    for z in [-3.75,-2.5,-1.49,-.1,.1,19.9,20.1,24,27.9]:
        section=local.slice(z).to_polygons()
        per_z[str(z)]=[dict(count=len(poly),across_x_mm=float(np.ptp(poly[:,0])),across_y_mm=float(np.ptp(poly[:,1]))) for poly in section]
    print('hardware',len(nodes),[len(v) for v in found.values()],per_z,flush=True)
    write('hardware.json',dict(scene_nodes=len(nodes),components=found,local_bolt_z_sections=per_z))
if __name__=='__main__':
    axle_checks()
    hardware()
