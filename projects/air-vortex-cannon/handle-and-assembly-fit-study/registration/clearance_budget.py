"""Relate whole-ring fit allowance to slot travel, for pure axial shell and rail shifts."""
import argparse
import json
from pathlib import Path
from rail_fit import solid, volume, HERE, ROOT as DEFAULT_ROOT

def first_true(lo,hi,fn):
    assert fn(hi) and not fn(lo)
    for _ in range(22):
        mid=(lo+hi)/2
        if fn(mid):hi=mid
        else:lo=mid
    return hi

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=DEFAULT_ROOT);root=p.parse_args().root
    core=root/'assembly-study'
    shell={i:solid(root/f'design-c/joints/reinforced-shells/lower-only-shell-{i}-assembled.stl') for i in (6,8,7)}
    upper=solid(core/'parts/assembled-03.stl')
    datums=json.loads((core/'core-assembly.json').read_text())['joints']
    results=[]
    for desired in (.02,.03,.05,.10):
        nexts={}
        for i,j in ((6,8),(8,7)):
            nexts[f'{i}-{j}']=first_true(0.,1.2,lambda d:shell[i].min_gap(shell[j].translate((0,0,-d)),.15)>=desired)
        rear_shift=sum(nexts.values())
        upper_ahead=first_true(0.,.3,lambda d:volume(shell[7],upper.translate((0,0,-d)))<1e-9)
        total_upper_shift=rear_shift+upper_ahead
        front=datums[0]
        centers=front['axial_tangent_mismatch_mm']-front['axial_tangent'][2]*total_upper_shift
        # 16.0 opening and 15.3 straight upper pin in each of shell and receiver.
        free=.35-abs(centers)/2
        results.append({'nominal_shell_gap_goal':desired,'minimum_pair_axial_shifts_toward_outlet':nexts,
            'rear_total_shift':rear_shift,'upper_min_additional_shift_to_clear_rear_rim':upper_ahead,
            'minimum_upper_shift_toward_outlet':total_upper_shift,'front_upper_slot_mismatch':centers,
            'remaining_front_shank_one_sided_datum_allowance_after_centering':free})
    (HERE/'clearance-budget.json').write_text(json.dumps(results,indent=2)+'\n')
    print(results)
if __name__=='__main__':main()
