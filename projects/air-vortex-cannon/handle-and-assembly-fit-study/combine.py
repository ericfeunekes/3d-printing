"""Export the combined rest-pose study; verify the serialized GLB against all rigid pairs."""
import argparse
import itertools
import json
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh as tm


def as_solid(mesh):
    xyz, indices = np.unique(mesh.vertices, axis=0, return_inverse=True)
    faces = np.ascontiguousarray(indices[mesh.faces], dtype=np.uint64)
    result = mf.Manifold(mf.Mesh64(np.ascontiguousarray(xyz), faces))
    if result.status() != mf.Error.NoError or result.volume() <= 0:
        raise ValueError(f"Invalid rigid solid: {result.status()}")
    return result


def analyze(scene):
    solids = {}
    parts = {}
    for name in sorted(scene.graph.nodes_geometry):
        if name.startswith(('film-study','band-study')):
            continue
        transform, key = scene.graph[name]
        mesh = scene.geometry[key].copy()
        mesh.apply_transform(transform)
        mesh.apply_scale(1000)
        solids[name] = as_solid(mesh)
        parts[name] = mesh
    rows = []
    for left,right in itertools.combinations(solids, 2):
        a,b = parts[left].bounds, parts[right].bounds
        if (a[1] < b[0]).any() or (a[0] > b[1]).any():
            continue
        intersection=solids[left] ^ solids[right]
        assert intersection.status() == mf.Error.NoError
        value=intersection.volume()
        if value > .00001:
            rows.append({'pair':[left,right], 'volume_mm3':value})
    assert len(parts) == 29
    return rows


def combined_seats(scene, root, registrations):
    """Slice just inside the registered lands and measure both sides of a washer footprint."""
    transform,key=scene.graph["stock-4"]
    handle=scene.geometry[key].copy()
    handle.apply_transform(transform)
    handle.apply_scale(1000)
    shape=as_solid(handle)
    joints=json.loads((root/"design-c/joints/lower-assembly.json").read_text())["joints"]
    rows=[]
    for joint in joints:
        name=joint["id"]
        frame=np.array(joint["adapter_local_to_assembly"])
        screw_shift=np.array(registrations[name+"--shoulder-bolt-reference"])[:3,3]
        rail_shift=np.array(registrations["stock-4"])[:3,3]
        frame[:3,3]+=screw_shift
        local=shape.transform(np.linalg.inv(frame)[:3])
        land_z=11.04+(rail_shift-screw_shift)@frame[:3,2]
        cut=local.slice(land_z-.001)
        sides=[mf.CrossSection.square((40,20)).translate((-20,-20)),
               mf.CrossSection.square((40,20)).translate((-20,0))]
        cases=[]
        for diameter,bore in [(11.3,4.48),(12,4.3)]:
            annulus=mf.CrossSection.circle(diameter/2,256)-mf.CrossSection.circle(bore/2,256)
            for radius in (0.,.44,1.):
                for ang in np.arange(1 if radius==0 else 8)*np.pi/4:
                    footprint=annulus.translate(tuple(radius*np.array([np.cos(ang),np.sin(ang)])))
                    areas=[((cut^footprint)^side).area() for side in sides]
                    cases.append(dict(diameter=diameter,bore=bore,offset=radius,angle_rad=ang,
                                      areas_each_side_mm2=areas,total_mm2=sum(areas)))
        rows.append(dict(site=name,washer_to_land_mm=joint["outer_washer_local_z_mm"]-land_z,
                         land_above_key_tip_mm=land_z-10.9,
                         minimum_area_either_side_mm2=min(min(c["areas_each_side_mm2"]) for c in cases),
                         total_area_range_mm2=[min(c["total_mm2"] for c in cases),max(c["total_mm2"] for c in cases)],
                         cases=cases))
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('folder',type=Path,help='Study directory containing fitted handle, pins and placement records')
    args=parser.parse_args()
    root=args.root; folder=args.folder
    original=tm.load_scene(root/'design-c/presentation/selected-rest.glb')
    plan=json.loads((folder/'registration/registered.json').read_text())['world_mm_delta_matrices']
    datums=json.loads((root/'assembly-study/core-assembly.json').read_text())['joints']
    replacements={'stock-5':('film/centre-cap-0p50x45-rest-world-mm.stl',np.eye(4)),
                  'stock-4':('receiver/original-handle-with-six-integral-lands-assembled-mm.stl',np.eye(4)),
                  'stock-1':('pins/axle-R2p40-quarter-turn-world-mm.stl',np.eye(4))}
    for datum in datums:
        if datum['side']==1:
            replacements[f"stock-{datum['pin_object']}"]=(f"pins/{datum['id']}-seated-flex-pin-local.stl",datum['pin_local_to_assembly'])
    optional=folder/'registration/shell-replacements.json'
    if optional.exists():
        for key,path in json.loads(optional.read_text()).items():
            assert key in ('c-shell-6','c-shell-7','c-shell-8')
            replacements[key]=(path,np.eye(4))
    combined=tm.Scene()
    for name in sorted(original.graph.nodes_geometry):
        scaling,gkey=original.graph[name]
        assert np.allclose(scaling,np.diag([.001,.001,.001,1.]))
        src=original.geometry[gkey]; mesh=src.copy()
        if name in replacements:
            path,T=replacements[name]
            mesh=tm.load_mesh(folder/path)
            mesh.apply_transform(np.array(T))
            mesh.visual.vertex_colors=np.tile(src.visual.vertex_colors[0], (len(mesh.vertices), 1))
        combined.add_geometry(mesh,node_name=name,geom_name=name,transform=scaling@np.array(plan[name]))
    combined.metadata['description']='Combined rest-pose fit study, Revision C derivative; glTF metres. Rigid contacts and flexible schematic components are documented in README.md.'
    path=folder/'combined-fit-study.glb'
    combined.export(path)
    reopened=tm.load_scene(path)
    assert set(reopened.graph.nodes_geometry)==set(original.graph.nodes_geometry)==set(plan)
    for name in reopened.graph.nodes_geometry:
        T,k=reopened.graph[name]; before,g=combined.graph[name]
        assert np.allclose(T,before,atol=1e-12)
        assert len(reopened.geometry[k].faces)==len(combined.geometry[g].faces)
    review={'units':'cubic millimetres','rigid_parts':29,'pairs':406,'schematic_flexible_pieces':5,
            'reporting_threshold_mm3':.00001, 'replaced_nodes':sorted(replacements),
            'combined_bearing_seat_sections':combined_seats(reopened, root, plan),
            'original_rigid_overlaps':analyze(original), 'combined_rigid_overlaps':analyze(reopened)}
    (folder/'combined-check.json').write_text(json.dumps(review,indent=2)+'\n')
    print(json.dumps(review['combined_rigid_overlaps'],indent=2))


if __name__=='__main__':
    main()
