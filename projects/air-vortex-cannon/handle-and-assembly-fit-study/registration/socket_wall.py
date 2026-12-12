"""Measure through-wall separations along angular meridian sections around the two relieved rims."""
import argparse
import json
from pathlib import Path
import numpy as np
from rail_fit import ROOT as DEFAULT_ROOT,HERE,solid

def sample(s,z,cs,sn):
    hits=s.ray_cast((80*cs,80*sn,z),(130*cs,130*sn,z))
    assert len(hits)==2
    return [80+50*h.distance for h in hits]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=DEFAULT_ROOT);root=ap.parse_args().root
    result={}
    for j,name,z0,dz in [(8,'middle',84.,0.),(7,'rear',170.88,-.12)]:
        old=solid(root/f'design-c/joints/reinforced-shells/lower-only-shell-{j}-assembled.stl').translate((0,0,dz))
        new=solid(HERE/f'socket-relief-{name}.stl').translate((0,0,dz))
        min_old=min_new=10.;keypoints=[]
        z=z0+np.linspace(.00005,5.,251);ztest=z[z<=z0+3.7]
        for ia in range(180):
            a=(ia+.171)*np.pi/90;cs,sn=np.cos(a),np.sin(a)
            r0=np.array([sample(old,h,cs,sn) for h in z]);r1=np.array([sample(new,h,cs,sn) for h in ztest])
            ids=np.where(r1[:,0]-r0[:len(ztest),0]>.00005)[0]
            pts=np.stack((r0[:,1],z),axis=-1);tan=np.diff(pts,axis=0);len2=(tan**2).sum(axis=1)
            for old_new,inner in [('source',r0[:len(ztest),0]),('candidate',r1[:,0])]:
                starts=np.stack((inner[ids],ztest[ids]),axis=-1)
                diff=starts[:,None,:]-pts[None,:-1,:]
                proj=np.clip((diff*tan).sum(axis=-1)/len2,0.,1.)
                dist=np.linalg.norm(diff-proj[:,:,None]*tan,axis=-1)
                mid,seg=np.unravel_index(np.argmin(dist),dist.shape);val=dist[mid,seg]
                if old_new=='source':min_old=min(min_old,val)
                elif val<min_new:
                    min_new=val;keypoints=[float(a*180/np.pi),float(starts[mid,1]),float(z[seg]+proj[mid,seg]*(z[seg+1]-z[seg]))]
        result[name]={'source_min_meridional_distance_at_affected_inner_sites_mm':min_old,'candidate_min_meridional_distance_at_affected_inner_sites_mm':min_new,
                      'candidate_location_angle_in_degrees_and_inner_outer_z_mm':keypoints,
                      'scope':'180 angular sections, 0.02 mm axial sampling, minimum Euclidean distance from affected inner surface samples to exterior wall polylines in the same meridional plane. Open rim end faces excluded. Not full 3D wall certification.'}
        print(name,result[name],flush=True)
    (HERE/'socket-wall.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
