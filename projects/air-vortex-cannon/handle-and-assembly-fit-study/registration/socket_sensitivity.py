"""Perturb the revised full shell pairs, treating the earlier shell as the datum."""
import argparse,json,math
from pathlib import Path
from rail_fit import ROOT as DEFAULT_ROOT,HERE,solid,volume

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=DEFAULT_ROOT);root=p.parse_args().root
    s=[solid(root/'design-c/joints/reinforced-shells/lower-only-shell-6-assembled.stl'),
       solid(HERE/'socket-relief-middle.stl'),solid(HERE/'socket-relief-rear.stl').translate((0,0,-.12))]
    out={}
    for key,m,f in [('front-middle',s[0],s[1]),('middle-rear',s[1],s[2])]:
        out[key]=[]
        for eccentric,z in [(0,0),(.10,0),(0,.10),(.10,.10),(.10,.15),(.15,.10),(.20,.10)]:
            obs=[]
            for direction in ([0,45,90,135,180,225,270,315] if eccentric else [0]):
                a=math.radians(direction);pose=f.translate((eccentric*math.cos(a),eccentric*math.sin(a),z))
                obs.append((m.min_gap(pose,.5),volume(m,pose)))
            out[key].append({'relative_xy_eccentricity_mm':eccentric,'relative_socket_z_mm':z,'minimum_gap_over_directions':min(r[0] for r in obs),'maximum_intersection_over_directions_mm3':max(r[1] for r in obs)})
        print(key,out[key],flush=True)
    (HERE/'socket-sensitivity.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
