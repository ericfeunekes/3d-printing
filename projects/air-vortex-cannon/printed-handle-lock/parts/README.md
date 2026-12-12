# Captive printed handle slider

Each station has two guides fused to its handle lands and one separately printed slider. The crossbar goes through the flanged tongue and seats in the far guide. A square-faced tooth holds it closed. A separate side keeper on the handle catches a lug on the slider at the open end of travel.

## Normal operation

1. Move the slider toward the tongue. Its sloping tooth face passes under the fixed bridge. When the tooth clears the bridge, the spring returns and its square face blocks withdrawal. The opposite tip protrudes 3.9 mm from the far guide in the fully closed position.
2. With the handle unloaded, press the raised pad toward the handle. The spring beam bends between its root at local y = 9 mm and the pad centered near y = 24.5 mm. The modeled full press moves this point 2.4 mm. Raised cheeks project 1.2 mm above the relaxed pad at both sides. The end facing +y stays accessible.
3. Slide 6 mm toward +y while keeping the pad pressed, then release it. Continue sliding until the lug reaches the side keeper at 16 mm total travel. The crossbar tip then clears the side of the tongue by 2.1 mm. The side keeper holds the slider on the handle.

For first installation, leave the tongue out and introduce the slider's narrow tip from the +y end of the guide. Engage the main bearing and the two rails under the toe. Push through the side keeper's lead-in ramp. Its flexible arm moves sideways toward −x as the rigid lug passes. The side keeper springs back behind the lug. Continue to the locked position, or return to the open stop before placing the handle over the shell tongues. This installation motion is separate from pressing the tab during normal removal of the handle.

## Model and checks

The station frame uses millimetres, with x axial, +y toward the open stop and +z outward from the handle. The guide feet extend to z = 10.3 mm at y = −6.6 to −4.2 mm and y = +4.2 to +6.6 mm. The crossbar spans x = ±3.5 mm and z = 12 to 15.5 mm. Both STLs and STEP files use the same origin. Only the two relaxed guides and the relaxed slider should be used as manufacturing geometry. Fuse the guides to their matching handle lands. The deflected parts and compound poses are for inspection.

The fixed bridge overlaps the relaxed latch shoulder by 0.96 mm. Two rails retain a flange under the rigid slider toe. Directly below the tooth, the flange can move down by 0.25 mm or up by 0.20 mm in the ideal model. This gives approximately 0.71 mm of vertical engagement at the lower position. The tooth can travel 0.20 mm in the opening direction before it meets the bridge. The square shoulder carries that contact. A person can close the slider using the sloped opposite face. When the slider is open, the independent lug and keeper overlap laterally by 1.08 mm in the centered position.

Rebuild the component and pose files with FreeCAD 1.1 Python and inspect the local check results using the commands below. The model imposes a plausible beam shape to evaluate mating travel. The small-deflection estimate excludes stress at the root corners and the effect of print orientation. Actual button force, dimensional accuracy, fatigue, accidental release and holding strength need physical testing.

```sh
python make_latch.py
python verify_latch.py
```

[Editable FreeCAD Python model](make_latch.py) · [Component and pose exports](exports/) · [Geometric checks](verify_latch.py) · [Check results](mating-checks.txt)
