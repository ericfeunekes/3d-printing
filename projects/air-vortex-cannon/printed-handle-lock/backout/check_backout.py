"""Independent rigid-body check on exported handle-latch STLs (station-local mm).
Run using FreeCAD's Python with ../runtime on PYTHONPATH. In output, Euler XYZ
angles are in degrees. The search uses inscribed rectangular portions of solids;
it finishes by intersecting the actual exported solids at the reported pose.
"""
import argparse
import hashlib
import json
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh
from scipy.optimize import differential_evolution, minimize
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent

def load(path):
    return solid(trimesh.load_mesh(path))

def solid(mesh):
    v, indices = np.unique(mesh.vertices, axis=0, return_inverse=True)
    return mf.Manifold(mf.Mesh64(np.ascontiguousarray(v), np.ascontiguousarray(indices[mesh.faces], dtype=np.uint64)))

def box(lo, hi):
    return mf.Manifold.cube(np.subtract(hi, lo)).translate(lo)

def volume(a, b):
    return max(0., float((a ^ b).volume()))

def spec(lo,hi):
    lo,hi=np.array(lo),np.array(hi)
    return (hi+lo)/2,(hi-lo)/2

def actual_box(s,lo,hi):
    b=box(lo,hi)
    missing=(b-s).volume()
    assert abs(missing) < .0001, (lo,hi,missing)
    return spec(lo,hi)

def search(moving,fixed,mode,revised):
    body=actual_box(moving,[-3.5,-10.5,12],[3.5,9,15.5])
    guide=[]
    def add(lo,hi):
        guide.append(actual_box(fixed,lo,hi))
    for y0,y1 in [(-6.6,-4.2),(4.2,6.6)]:
        add([-5.65,y0,10.3],[5.65,y1,11.65]);add([-5.65,y0,15.85],[5.65,y1,17.65])
        add([3.85,y0,11.6],[5.65,y1,17.65]);add([-5.65,y0,11.6],[-3.85,y1,17.65])
    add([2.90,6.55,10.95],[5.65,23.1,11.65]);add([-5.65,6.55,10.95],[-2.9,23.1,11.65])
    add([2.90,6.55,15.85],[5.65,23.1,17.75]);add([3.85,6.55,11.55],[5.65,23.1,17.75])
    add([-5.65,6.55,12.5],[-3.85,7.95,15.3])
    wall=actual_box(fixed,[-7.45,9.6,12.65],[-6.,25.,15.2])
    lug=actual_box(moving,[-5.15,8.,12.65],[-3.3,9.,15.15])
    extra=[(body,wall),(lug,wall)]
    if revised:
        foot=actual_box(moving,[-3.6,12.5,10.03],[3.6,25.8,10.75])
        shelf=actual_box(fixed,[-5.65,17.75,8.65],[5.65,23.1,9.78])
        extra.extend((foot,k) for k in [shelf,*guide])
    # Intersecting even these inscribed rectangular slices would block the complete object.
    if mode=='closed':
        target=actual_box(moving,[-2.30,20.25 if revised else 19.95,15.55],[2.30,20.85,17.03]); gate=actual_box(fixed,[-6.4 if revised else -2.8,21.05,16.07 if revised else 15.95],[5.65,23.05,17.75]); offset=1.45
        pivot=[0,20.4,16.29]; bounds=[(-4,4),(-7,7),(-4,4),(-1.65,1.65),(-1.4,1.4)]
    else:
        target=actual_box(moving,[-5.15,8.0,12.65],[-3.3,9.0,15.15]); gate=actual_box(fixed,[-7.45,25.0,12.65],[-4.07,25.25,15.2]); offset=16.65
        pivot=[-4.225,8.5,13.9]; bounds=[(-9,9),(-10,10),(-12,12),(-4.5,2.2),(-2.3,2.3)]
    pivot=np.array(pivot)
    pairs=[(body,g) for g in guide]+list(extra)+[(target,gate)]
    mc,mh,fc,fh=[np.array(k) for k in zip(*[(a[0],a[1],b[0],b[1]) for a,b in pairs])]
    eye=np.eye(3)
    def pose(q):
        rot=Rotation.from_euler('xyz',q[:3],degrees=True).as_matrix()
        tran=pivot+np.array([q[3],offset,q[4]])-rot@pivot
        return rot,tran
    def gaps(q):
        rot,tran=pose(q)
        # Separating axis theorem for each oriented cuboid versus each fixed cuboid.
        axes=np.vstack([eye,rot.T,np.cross(eye[:,None,:],rot.T[None,:,:]).reshape(9,3)])
        norm=np.linalg.norm(axes,axis=1);axes=axes[norm>1.e-10]/norm[norm>1.e-10,None]
        return (np.abs((mc@rot.T+tran-fc)@axes.T)-fh@np.abs(axes.T)-mh@np.abs(rot.T@axes.T)).max(axis=1)
    def fun(q):
        g=gaps(q)
        return -g[-1]+200*np.maximum(-g[:-1],0).sum()
    qs=[]
    for seed in (284,650,1971):
        rough=differential_evolution(fun,bounds,seed=seed,maxiter=180,popsize=9,tol=1e-7,polish=False)
        res=minimize(lambda q:-gaps(q)[-1],rough.x,method='SLSQP',bounds=bounds,constraints=[{'type':'ineq','fun':lambda q:gaps(q)[:-1]}],options={'maxiter':300,'ftol':1e-10})
        qs.append(res.x if np.min(gaps(res.x)[:-1])>-.00001 else rough.x)
    q=max(qs,key=lambda q:gaps(q)[-1]);rot,tran=pose(q)
    posed=moving.transform(np.column_stack([rot,tran])); g=gaps(q)
    return dict(gate=mode, reference_pivot=pivot.tolist(),pivot_axial_displacement=offset,search_limits=bounds,angles_xyz_and_xz_displacement=q.tolist(), full_transform=np.column_stack([rot,tran]).tolist(), guide_only_min_sat_gap_mm=float(np.min(g[:-1])), target_sat_gap_mm=float(g[-1]), exported_overlap_mm3=volume(posed,fixed), trial_target_gaps_mm=[float(gaps(a)[-1]) for a in qs])

def run(parts,out,baseline):
    gn=load(parts/'guide_negative.stl');gp=load(parts/'guide_positive.stl'); slider=load(parts/'slider_relaxed.stl');g=gn+gp
    assert all(s.status()==mf.Error.NoError and s.volume()>0 for s in (gn,gp,slider,g))
    result={'sha256':{k.name:hashlib.sha256(k.read_bytes()).hexdigest() for k in [parts/'guide_negative.stl',parts/'guide_positive.stl',parts/'slider_relaxed.stl']}}
    for mode in ('closed','open'):
        result[mode]=search(slider,g,mode,not baseline);print(mode,result[mode],flush=True)
    result['axial']={str(off):volume(slider.translate((0,off,0)),g) for off in (-.1,0,.19,.21,1.45,4,6,13.9,16,16.05,16.65)}
    result['tongue_seating']={}
    for f in sorted((HERE.parent/'tongues').glob('*-tongue-local.stl')):
        t=load(f);result['tongue_seating'][f.stem]={str(z):volume(t,slider.translate((0,0,z))) for z in (0,.45,.51,1,2,4,6.39,6.41,7)}
    out.write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('parts',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--baseline',action='store_true');a=ap.parse_args();run(a.parts,a.output,a.baseline)
