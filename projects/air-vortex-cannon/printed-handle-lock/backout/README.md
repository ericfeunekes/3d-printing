# Independent handle-latch backout and false-seating check

The revised square shoulder catches an unpressed, rigid slider even when the slider uses the available guide play in the poses tested. A slider can also close above a misseated tongue. **At each station, look between the two guide hoops for the tongue crown crossing over the bar.** The correctly seated crown stands 2.90 mm above the top of the bar. Normal sight lines from outside the complete assembled model first hit the tongue at the center and the slider on either side of the nearby guide. With the handle withdrawn 6.41 mm, the centered bar obscures the center of the tongue at all three mounts.

## What catches and when

The closed station has 0.20 mm of axial play before the relaxed tooth reaches the bridge. At 0.21 mm withdrawal the actual revised exports have 0.0442 mm³ of solid interference. At 16.00 mm open travel the centered slider is clear of the tongue and touches its captive stop. At 16.05 mm the open stop intersects by 0.1350 mm³. The open stop can be intentionally deflected for installation. These checks held that keeper in its relaxed shape.

When closing, the cam starts to contact the bridge about 4.531 mm before home. The bar already crosses the tongue and engages 1.77 mm of the far hoop’s 2.40 mm thickness. The far hoop is fully covered at 3.90 mm short. The retaining shoulder snaps past the bridge 0.20 mm before home. A push that ends at the first resistance can leave the slider unsecured. Calculations use the end of the slider at −10.50 mm, the hoop from −6.60 to −4.20 mm, and the 21.05 mm bridge face. The relaxed closing cam just begins to collide at 4.53 mm and is clear at 4.55 mm in the original STL coordinates.

## Rigid-pose search

The solver searches pitch, roll, yaw, lateral movement, and height at a fixed stage of axial withdrawal. Three seeded differential-evolution searches followed by a constrained geometric refinement seek the greatest separation between the losing faces. Verified inscribed boxes supply the constraints, so leaving out curved portions can admit extra candidate motion. The candidate with the least interference is then checked against the entire exported guide and slider solids. The search is bounded and numerical. Angles, ranges, output hashes, transforms, and all three runs appear in the accompanying JSON.

| Gate | Target penetration at the best searched guide-fitting pose | Full exported solid interference at that pose |
| --- | ---: | ---: |
| Initial unpressed closed shoulder, 1.45 mm withdrawal | 0.274 mm | 1.3415 mm³ |
| Revised unpressed closed shoulder, 1.45 mm withdrawal | 0.710 mm | 3.5435 mm³ |
| Revised relaxed open keeper, 16.65 mm withdrawal | 0.589 mm | 0.8641 mm³ |

The closed search covered pitch and yaw of ±4° and roll of ±7°. For the open keeper, it covered pitch ±9°, roll ±10°, and yaw ±12°. The target penetration is the minimum overlap of projections on a separating axis of the two inscribed boxes at the winning pose. It describes geometry. Force to release, accidental button contact, and resistance after repeated use require physical tests.

The revised shelf also gives a separate closed-position bound. In the slider, the crest at 17.03 mm lies directly over the foot underside at 10.03 mm. At the chosen 21.25 mm gate plane, a 15° tilt can offset the pair laterally or axially by at most 1.812 mm. Provided the tooth center stays over the bridge and its corresponding foot point remains on the shelf, this leaves at least `9.78 + 7.00 × cos(15°) − 16.07 = 0.471 mm` of vertical interference. The shelf extends from 17.75 to 23.10 mm axially and spans ±5.65 mm laterally. As an illustration, a combined adverse shift of 0.20 mm in these heights still leaves 0.271 mm in that bounded construction. Actual printed dimensional error and beam deflection were not measured.

## Handle partly seated

In all three exported tongues, the level, centered bar fits the actual window 0.45 mm away from full seating. At 0.51 mm it intersects the roof by 0.476 mm³. At 6.39 mm contact remains. At 6.41 mm the bar lies completely beyond the tongue. The centered geometric threshold is 6.40 mm. With the bar 0.19 mm high within the guides, the false closed position becomes available at 6.21 mm. A second guide-clear pose using 0.29 mm of rise and −0.45° pitch clears the tongue by 6.137 mm. These are positions of the fully closed slider. Earlier positions might be possible with different errors, guide play, or a displaced handle. The sight-line check distinguishes the demonstrated centered false position from correct capture on the combined assembly.

## Reproduce

From `backout/`, with the `manifold3d`, `trimesh`, NumPy and SciPy environment available, run the following. The initial three STLs are retained under `baseline/` for comparison. The separately produced design-author motion study is outside this directory.

```sh
python check_backout.py --baseline baseline baseline.json
python check_backout.py ../parts/exports revised.json
python check_seating.py ../parts/exports ../tongues false-seating.json
python check_sight.py /path/to/air-vortex-cannon ../integration/exports/all-three-locks.glb sight.json
```
