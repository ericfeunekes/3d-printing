"""Geometric mating and negative controls. All coordinates in station-local mm."""
from functools import cache
from make_latch import *


@cache
def moving(frac):
    return slider(frac)


@cache
def outer(frac):
    return positive_guide(frac)


near = negative_guide()
far = outer(0)
tongue = box(-6.6,6.6,-3.4,3.4,10.9,18.4).cut(box(-4,4,-3.5,3.5,11.5,16))


def interference(shape, dy, keeper=0):
    s = shifted(shape,dy)
    return [s.common(g).Volume for g in (near,outer(keeper),tongue)]


def roof_fraction(t):
    # Analytic interference between the closing ramp/crest and the flat keeper.
    lo = max(17.6,21.05-t)
    hi = min(20.85,23.05-t)
    if hi <= lo:
        return 0
    ys = [lo+(hi-lo)*i/50 for i in range(51)]
    ys += [20.25] if lo <= 20.25 <= hi else []
    def top(y):
        return 15.56+(TOOTH_TOP-15.56)*min(1,(y-17.6)/2.65)
    return max([0]+[(top(y)-FIXED_EDGE+.008)/bent(y,ROOT_Y,PRESS_Y,TIP_DROP) for y in ys])


def install_fraction(t):
    # Moving lug spans y8..9. Only the keeper nose can intersect it.
    lo, hi = max(25,8+t), min(27.7,9+t)
    if hi <= lo:
        return 0
    frac = 0
    for i in range(41):
        y = lo+(hi-lo)*i/40
        inner = -4.07-1.9*max(0,y-25.25)/2.45
        frac = max(frac,(inner+5.15+.008)/bent(y,FLEX_ROOT_Y,KEEPER_Y,1.65))
    return frac


def assert_path(name, positions):
    maximum = 0
    worst = None
    n = 0
    for t,frac,k in positions:
        v = interference(moving(round(frac,7)),t,round(k,7))
        if max(v)>maximum:
            maximum = max(v)
            worst = (t,frac,k,v)
        n+=1
    print(f"{name}: {n} sampled states, greatest overlap {maximum:.8f} mm^3; witness {worst}",flush=True)
    assert maximum<1e-5


def main():
    assert_path("press at closed and release after passing bridge",
                [(t,i/10,0) for t in (0,6) for i in range(11)])
    assert_path("withdraw while pressed then free",[(i/2,1 if i/2<=6 else 0,0) for i in range(33)])
    print("straight closing and first-insertion cam trajectory uses 0.008 mm nominal clearance at active ramp",flush=True)
    ts = sorted({0,.19,.21,5.44,5.46,*[i/4 for i in range(65)]})
    assert_path("reverse travel closing cam",[(t,roof_fraction(t),0) for t in ts])
    ts = [15.9,16,16.01,16.2,16.5,17,17.25,17.5,18,18.5,19,19.5,19.7,20,27,35,40]
    assert_path("first insertion past side keeper",[(t,0,install_fraction(t)) for t in ts])
    for name,t in [("unpressed travel beyond locked stop",1.2),
                   ("pull beyond captive open stop",16.6),
                   ("reverse travel beyond closed stop",-.6)]:
        overlap=interference(moving(0),t)[1]
        print(f"{name}: {overlap:.4f} mm^3 solid intersection",flush=True)
        assert overlap>.1
    print("shoulder y-gap",21.05-20.85,"mm; open clearance to tongue",(-10.5+16)-3.4,
          "mm; locked tip protrusion",10.5-6.6,"mm",flush=True)
    print("locked tooth overlap",TOOTH_TOP-FIXED_EDGE,"mm; worst downward toe float",10.03-9.78,"mm")
    central_gap=FIXED_EDGE-(TOOTH_TOP-bent(20.25,ROOT_Y,PRESS_Y,TIP_DROP))
    print("pressed tooth clearance centrally",round(central_gap,4),"mm; after 0.20 mm upward float",round(central_gap-.2,4),"mm")
    print("maximum required fraction of full button press on sampled cam path",round(max(roof_fraction(i/100) for i in range(1601)),4))
    print("maximum required side deflection on sampled install cam",round(1.65*max(install_fraction(i/100) for i in range(1600,2001)),4),"mm")
    print("at full button press, rigid toe gap below beam at y25.8",
          round(14.35-bent(25.8,ROOT_Y,PRESS_Y,TIP_DROP)-11.6,4),"mm")
    print("small-deflection rectangular beam nominal peak surface strain: release",
          round(100*1.5*1.2*TIP_DROP/(PRESS_Y-ROOT_Y)**2,2),
          "%; initial install keeper at max displayed deflection",
          round(100*1.5*1.45*1.65/(KEEPER_Y-FLEX_ROOT_Y)**2,2),"%")
    print("These imposed deformations do not determine force, wear, vibration resistance, printed fit or strength.")


if __name__=='__main__':
    main()
