"""Check parallel sight lines to the crown and adjacent bar in the assembled GLB."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def first_hit(triangles, start, direction):
    first = None
    closest = float('inf')
    for name, vertices in triangles.items():
        v0, edge1, edge2 = vertices
        p = np.cross(direction, edge2)
        det = np.einsum('ij,ij->i',edge1,p)
        mask = np.abs(det)>1.e-10
        denom = np.where(mask,det,1)
        tv = start-v0
        u = np.einsum('ij,ij->i',tv,p)/denom
        q = np.cross(tv,edge1)
        v = q@direction/denom
        t = np.einsum('ij,ij->i',edge2,q)/denom
        hits = t[mask & (u>=-1.e-8) & (v>=-1.e-8) & (u+v<=1+1.e-8) & (t>0)]
        if len(hits) and np.min(hits)<closest:
            first,closest=name,float(np.min(hits))
    return [first,round(closest,3)]


def main(project, scene_path, output):
    joints=json.loads((project/'design-c/joints/lower-assembly.json').read_text())['joints']
    registered=json.loads((project/'handle-and-assembly-fit-study/registration/registered.json').read_text())['world_mm_delta_matrices']
    frames={j['id']:np.array(registered[j['id']+'--conforming-keyed-adapter'])@np.array(j['adapter_local_to_assembly']) for j in joints}
    scene=trimesh.load_scene(scene_path)
    triangles={}
    for name in scene.graph.nodes_geometry:
        frame,item=scene.graph[name];tri=scene.geometry[item].copy();tri.apply_transform(frame);t=tri.triangles*1000
        triangles[name]=t[:,0],t[:,1]-t[:,0],t[:,2]-t[:,0]
    results={'scene_sha256':hashlib.sha256(scene_path.read_bytes()).hexdigest(),'views':{}}
    for normal in [[0,0,1],[.6,0,1],[-.6,0,1],[0,-.4,1],[0,.4,1],[1,0,.6],[-1,0,.6]]:
        d=np.array(normal)/np.linalg.norm(normal)
        record={}
        for name,f in frames.items():
            dw=f[:3,:3]@d; hits=[]
            for target in [[0,0,18.4],[0,-3.8,15.5],[0,-8.0,15.5]]:
                world=f[:3,:3]@target+f[:3,3];hits.append(first_hit(triangles,world+300*dw,-dw))
            record[name]=hits
        results['views'][str(normal)]=record
    # Move the complete handle with all three closed bars along their common normal.
    common_axis = next(iter(frames.values()))[:3,2]
    assert all(np.allclose(f[:3,2],common_axis) for f in frames.values())
    raised = {k:(v[0]+6.41*common_axis, v[1],v[2]) if (k=='stock-4' or k.endswith(' slider')) else v for k,v in triangles.items()}
    results['false_pose_center_crown_first_hit_at_6p41_mm'] = {}
    for name,f in frames.items():
        crown = f[:3,:3] @ [0.,0.,18.4] + f[:3,3]
        results['false_pose_center_crown_first_hit_at_6p41_mm'][name] = first_hit(raised,crown+300*common_axis,-common_axis)
    output.write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results['false_pose_center_crown_first_hit_at_6p41_mm']))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',type=Path);p.add_argument('scene',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.project,a.scene,a.output)
