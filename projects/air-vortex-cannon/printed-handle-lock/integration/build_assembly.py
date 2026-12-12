"""Fuse the real handle guides and assemble the registered printed-lock candidate."""
import argparse
import json
from pathlib import Path
from itertools import combinations

import manifold3d as mf
import numpy as np
import trimesh as tm
from mesh_io import box_between, from_stl, mesh_of, save_closed, scene_solids, solid

PALETTE={'tongue':[46,142,176,255],'slider':[240,154,68,255],'handle':[82,107,108,255],'shell':[172,189,184,255]}


def colored_node(scene, name, shape, color):
    item = mesh_of(shape)
    item.visual.face_colors = color
    scene.add_geometry(item, node_name=name, geom_name=name, transform=np.diag([.001,.001,.001,1.]))


def colliding_pairs(bodies, threshold=.001):
    hits=[]
    for a,b in combinations(sorted(bodies),2):
        aa,bb = np.array(bodies[a].bounding_box()), np.array(bodies[b].bounding_box())
        if np.any(aa[:3]>bb[3:]) or np.any(bb[:3]>aa[3:]):
            continue
        overlap=(bodies[a]^bodies[b]).volume()
        if overlap>threshold:
            hits.append([a,b,overlap])
    return hits


def build(project, study):
    source, old, frames = scene_solids(project)
    output = study/'integration/exports'
    poses = study/'parts/exports'
    short=from_stl(poses/'guide_negative.stl')
    long=from_stl(poses/'guide_positive.stl')
    relaxed=from_stl(poses/'slider_relaxed.stl')
    original=old['stock-4']
    all_guides=[]
    feet={}
    for site,frame in frames.items():
        for label,guide in [('short',short),('long',long)]:
            installed=guide.transform(frame[:3])
            overlap=(installed ^ original).volume()
            if overlap<1:
                raise RuntimeError(f'{site} {label} has insufficient connection to the handle: {overlap} mm3')
            feet[site+' '+label]=overlap
            all_guides.append(installed)
    handle=mf.Manifold.batch_boolean([original,*all_guides],mf.OpType.Add)
    handle=save_closed(handle,output/'handle-with-guides-world-mm.stl')
    print('Verified handle with six joined guides',feet,flush=True)
    rear=from_stl(output/'rear-collar-relieved-world-mm.stl')
    bodies={name:shape for name,shape in old.items() if not name.startswith('bottom-')}
    bodies.update({'stock-4':handle,'c-shell-7':rear})
    for site,frame in frames.items():
        bodies[site+' tongue']=from_stl(study/'tongues'/f'{site}-tongue-local.stl').transform(frame[:3])
        bodies[site+' slider']=relaxed.transform(frame[:3])
    summary={'station_guide_union_mm3':feet,'rigid_components':len(bodies),
             'pairs':len(bodies)*(len(bodies)-1)//2,'intersections_over_0p001_mm3':colliding_pairs(bodies)}
    scene=tm.Scene()
    for name in sorted(source.graph.nodes_geometry):
        if name.startswith('bottom-'): continue
        transform,gkey=source.graph[name]
        if name in ('stock-4','c-shell-7'):
            colored_node(scene,name,bodies[name],PALETTE['handle' if name=='stock-4' else 'shell'])
        else:
            scene.add_geometry(source.geometry[gkey].copy(),node_name=name,geom_name=name,transform=transform)
    for name,shape in bodies.items():
        if name.startswith('bottom-'):
            colored_node(scene,name,shape,PALETTE[name.split()[-1]])
    model=output/'all-three-locks.glb'
    scene.export(model)
    rendered=tm.load_scene(model)
    assert set(rendered.graph.nodes_geometry)==set(scene.graph.nodes_geometry)
    reread={}
    for name,target in bodies.items():
        tr,key=rendered.graph[name]
        m=rendered.geometry[key].copy()
        m.apply_transform(tr)
        m.apply_scale(1000.)
        reread[name]=solid(m)
        if not np.allclose(reread[name].bounding_box(), target.bounding_box(), rtol=0, atol=.00005):
            raise ValueError(f'Pose changed on GLB export: {name}')
    summary['reopened_glb_intersections_over_0p001_mm3']=colliding_pairs(reread)
    # Extract only the mating faces needed for a hand-held fit sample.
    site='bottom-middle'; frame=frames[site]; inv=np.linalg.inv(frame)
    local_handle=handle.transform(inv[:3]); local_shell=bodies['c-shell-8'].transform(inv[:3])
    handle_crop=box_between([-18,-28,-5],[25,49,35])
    shell_crop=box_between([-22,-21,-16],[22,21,7])
    coupon_handle=save_closed(local_handle^handle_crop,output/'middle-handle-coupon-local.stl')
    coupon_shell=save_closed(local_shell^shell_crop,output/'middle-shell-coupon-local.stl')
    local=tm.Scene()
    colored_node(local,'cut handle and guides',coupon_handle,PALETTE['handle'])
    colored_node(local,'cut shell',coupon_shell,PALETTE['shell'])
    colored_node(local,'tongue',bodies[site+' tongue'].transform(inv[:3]),PALETTE['tongue'])
    colored_node(local,'slider',relaxed,PALETTE['slider'])
    local.export(output/'middle-joint.glb')
    (output/'assembly-check.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('study',type=Path)
    args=parser.parse_args()
    build(args.project,args.study)
