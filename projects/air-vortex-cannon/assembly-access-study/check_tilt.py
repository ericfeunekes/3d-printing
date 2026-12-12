"""Bare middle shell insertion through rear opening. Install VTK/NumPy/SciPy; run beside check_access.py."""
import argparse
import functools
from pathlib import Path
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from check_access import load_scene

def poly(tris):
    vs, ix = np.unique(tris.reshape(-1,3), axis=0, return_inverse=True)
    points=vtk.vtkPoints()
    points.SetData(numpy_to_vtk(vs,deep=True))
    faces=vtk.vtkCellArray()
    faces.SetData(numpy_to_vtkIdTypeArray(np.arange(0,len(ix)+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(ix.astype(np.int64).ravel(),deep=True))
    mesh=vtk.vtkPolyData();mesh.SetPoints(points);mesh.SetPolys(faces)
    return mesh

def probe(root,show=False):
    scene=load_scene(root/'handle-and-assembly-fit-study/combined-fit-study.glb')
    detector=vtk.vtkCollisionDetectionFilter()
    transforms=[vtk.vtkTransform(),vtk.vtkTransform()]
    for i,name in enumerate(('c-shell-8','c-shell-7')):
        detector.SetInputData(i,poly(scene[name][0]))
        detector.SetTransform(i,transforms[i])
    detector.SetNumberOfCellsPerNode(2);detector.SetCollisionModeToFirstContact()
    detector.SetBoxTolerance(0.00001);detector.SetCellTolerance(0)
    @functools.lru_cache(None)
    def hit(z, y=0., angle=0.):
        t=transforms[0]
        t.Identity();t.Translate(0,y,z+174);t.RotateX(angle);t.Translate(0,0,-174)
        detector.Update()
        result=detector.GetNumberOfContacts()>0
        if result and show:
            print("contact at",tuple(round(x,3) for x in detector.GetContactsOutput().GetPoint(0)),flush=True)
        return result
    return hit


def main():
    from math import radians, sin, cos
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    root=parser.parse_args().root
    hit=probe(root,show=False)
    print("November registered GLB, two bare shells. Rear fixed; middle moving. Units mm.")
    print("First triangle contact in VTK, zero cell tolerance. Sampled poses only.")
    print("Axial start and seat, without tilt/offset")
    for travel in (180,30,15,10,5,2,0):
        print(f"  +{travel}: {'contact' if hit(travel) else 'clear'}")
    print("Parallel shells: clear upward offsets among 0, .25, .5, .75, 1, 1.25, 1.5, 1.75, 2 mm")
    for travel in (0,1,2,3,4,5,7,10,12,15,18):
        print(f"  +{travel}: {[y for y in np.arange(0,2.01,.25).tolist() if not hit(travel,y)]}")
    print("Pitch about X through (0,-114.5,174), then upward and rearward offsets.")
    def pitched(travel,up,angle):
        r=radians(angle)
        return hit(travel+114.5*sin(r),up+114.5*(cos(r)-1),angle)
    print("Seat, no offsets: clear angles among 0..11 degrees")
    print([a for a in range(12) if not pitched(0,0,a)])
    print("Critical lower-lip crossing: contact-free angles among -8..+12 degrees")
    for travel,up in [(1.9,1.34),(1.9,1.38),(3,1.4)]:
        print(f"  rearward {travel}, upward {up}: {[a for a in range(-8,13) if not pitched(travel,up,a)]}")
    print("Witnesses at lower-lip crossing: first contact on the surface of fixed rear shell")
    hit_verbose=probe(root,show=True)
    for angle in (-4,0,2,4,6,8,10):
        print(f"  rearward 1.9, upward 1.38, angle {angle} degrees",flush=True)
        r=radians(angle)
        hit_verbose(1.9+114.5*sin(r),1.38+114.5*(cos(r)-1),angle)
    print("Rigid pitches about this axis and tested offsets only. No claims for arbitrary 6-DOF paths or flexible printed walls.")

if __name__=='__main__':
    main()
