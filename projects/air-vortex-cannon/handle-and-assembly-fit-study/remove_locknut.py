"""Compare the free screw and captured metal stack in a reopened assembly, in world mm."""
import argparse
import json
from pathlib import Path
import numpy as np
import trimesh
from combine import as_solid


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    scene=trimesh.load_scene(args.folder/'combined-fit-study.glb')
    def load(name):
        transform,key=scene.graph[name]
        m=scene.geometry[key].copy()
        m.apply_transform(transform)
        m.apply_scale(1000)
        return as_solid(m)
    handle=load('stock-4')
    record=json.loads((args.root/'design-c/joints/lower-assembly.json').read_text())
    output={}
    for site in record['joints']:
        prefix=site['id']+'--'
        screw=load(prefix+'shoulder-bolt-reference')
        washer=load(prefix+'outer-M4-wide-washer-reference')
        inner=load(prefix+'inner-M5-wide-washer-reference')
        adapter=load(prefix+'conforming-keyed-adapter')
        shell=load('c-shell-'+str(site['shell_object']))
        fixed=(washer,inner,adapter,handle,shell)
        direction=-np.array(site['outward_axis'])
        # The convex hull of each end-position screw bounds the continuous sweep.
        # Its wide head would also fill the shank clearance, so test the actual
        # shape on a fine translation grid rather than expanding the whole screw.
        distances=np.arange(0.,33.001,.5)
        peak=0.
        for d in distances:
            moved=screw.translate(d*direction)
            peak=max(peak,max((moved^f).volume() for f in fixed))
        final=screw.translate(distances[-1]*direction)
        # With thread engagement, the nut and screw carry the outer washer
        # inward together. The moving washer is the first obstacle to withdrawal.
        lo,hi=0.,1.
        for _ in range(22):
            mid=(lo+hi)/2
            if (washer.translate(direction*mid)^handle).volume()>1e-5: hi=mid
            else: lo=mid
        output[site['id']]=dict(
            free_screw_withdrawal_mm=distances[-1],sample_step_mm=.5,
            largest_sampled_common_volume_mm3=peak,
            withdrawn_screw_gap_from_adapter_mm=final.min_gap(adapter,40),
            positive_thread_capture_assumed=True,
            outer_washer_to_handle_first_contact_interval_mm=[lo,hi])
    (args.folder/'locknut-removal.json').write_text(json.dumps(output,indent=2)+'\n')
    print(output)
if __name__=='__main__':main()
