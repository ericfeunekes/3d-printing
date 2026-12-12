# Printed handle lock tested in the assembled model

**Prototype the middle joint.** The three-site CAD assembly supports a hardware-free handle with a separate printed slider at each mount. The flanged tongue takes the handle load through a transverse bar. A small spring tooth blocks the slider from backing out. The independent checks found a loose-bar tilt that weakened the first latch and a false closure that is still possible if the handle is lifted away from the shell.

[Open the complete model](integration/exports/all-three-locks.glb) · [Open the middle joint](integration/exports/middle-joint.glb) · [Watch the latch move](visual/latch-motion.gif)

![Handle mounts and engagement check](visual/placement.png)

## Closing and opening the handle

The six guide feet form part of one handle. The same slider fits all three stations. Each shell has its own curved tongue. Fit the sliders to the handle on the bench and leave them open. Nest the bare shells through the wide rear opening. Support the body and handle, then feed the front tongue in from the back, push it outward through the aligned openings and close that slider. Repeat for the middle and rear. This sequence lets one person handle one loose tongue at a time. Support the handle and catch each tongue inside during disassembly. Fit the rear diaphragm after the interior fastener work.

As the bar slides closed, a ramp depresses the tooth. The tooth rises behind the fixed catch during the final 0.20 mm of travel. The bar then passes through the tongue and bears in both guide hoops. To open, press the guarded pad toward the handle, withdraw the bar 6 mm, let the pad rise and continue to the 16 mm open stop. An independent side keeper keeps the slider on the handle. The guides and the side keeper have an initial insertion path for installing the loose slider. [Individual components, poses and dimensions](parts/README.md)

![Locked, pressed and open views of the latch and its cross-sections](visual/latch-operation.png)

## Where the first design failed

The first tooth had 1.08 mm of nominal engagement. A reviewer found a physically distinct, collision-free tilted position in the actual STEP solids that left only 0.22 mm. The revised guide supports a flange under the slider directly below the catch. The tooth now engages by 0.96 mm centered and 0.71 mm with the rigid slider resting on the lower shelf. The original unfavorable tilt now collides with the guide. A separate multi-axis search failed to bypass the closed catch or open keeper within its tested ranges. The check includes the initial solids for comparison. [Backout and partial-seating tests](backout/README.md) · [Shelf and finger results](vibration/results.txt)

Two smaller clashes also needed changes. The original slider toe touched the front and middle handle surfaces. Tapering its underside cleared both. The shell reinforcement intersected the initial tongues, and the rear collar relief left only about 46% of the old rear flange bearing surface available. Moving the flange inward and contouring the rear tongue to the actual relief restored support opportunities on both sides. The rear tongue first meets the collar after about 0.16 mm of outward movement. At that point nearly all of its 535 mm² sampled projected land is within 0.10 mm of contact. Actual load distribution depends on the print. [Tongue measurements and source solids](tongues/README.md)

## Collision and capture results

| Test | Result on the revised parts |
|---|---|
| Shell nesting | The exported rear collar relief removes 325 mm³. The complete straight insertion of the middle shell has a 0.193 mm radial clearance lower bound. [Shell result](integration/exports/rear-check.json) |
| Handle and tongue installation | The open sliders clear the tongues. Seating the handle first and installing one tongue at a time also clears at all three stations. Minimum tongue-to-shell clearance through insertion is 0.164 / 0.153 / 0.162 mm, front to rear. |
| Slider and button travel | The actual slider clears its tongue window across the full 16 mm stroke. The manually controlled release clears in both directions. Separate CAD checks cover 69 sampled ramp-closing states and 17 initial keeper-installation states, with imposed flexure. |
| Deliberate interference tests | Pulling an unpressed slider 1.2 mm produces 4.21 mm³ of solid interference with the catch. Pulling 0.6 mm beyond the open stop produces 1.50 mm³. Trying to lift the handle 1 mm with a correctly closed bar produces 23.80 mm³ at each tongue roof. These volumes identify the parts that block the motion. |
| Human access | A 16 × 20 × 14 mm fingertip envelope centered directly over the button hits the guards. Two staggered fingertip envelopes pinching the outboard end clear the actual handle and shell at all three stations through the initial press and 6 mm pull. The two middle guides also clear the reference gripping-hand ellipsoid by at least 1.1 mm. Skin compression, friction, operating force and comfort require a person with the print. [Finger poses](integration/exports/finger-check.json) · [Grip clearance](integration/exports/grip-check.json) |
| Tolerances | The locked slider comes within 0.05 mm of the handle. The full prescribed press leaves about 0.05 mm between the spring and its toe at the outer end. The closest certified lower bound during handle approach is 0.006 mm at the rear shell. Print error, rubbing or debris can matter at this scale. |

The motion verifier used the complete swept solids for translations and an adaptive distance bound for the approaching handle and shells. Controls detected a thin obstruction between clear endpoints, a body wholly inside another solid, and the difference between an open hole and a filled block. The reopened assembly GLB was also checked for all 190 pairs of 20 rigid parts. All handle lock pairs cleared at rest. Two other pairs had small common volumes: the previously recorded centre diaphragm snap (0.0183 mm³) and the rear clamp plane (0.0085 mm³ distributed over less than 0.000005 mm of STL coordinate rounding). [Independent motion verification](verification/README.md) · [Reopened assembly results](integration/exports/assembly-check.json) · [Latch checks](parts/mating-checks.txt)

**Check the tongue as well as the click.** At every station an unseated handle can let a bar close above the tongue. With guide play, a false closed pose exists at about 6.14 mm separation. With the bar correctly seated, the crown of the tongue is visible above the middle of the bar, and the end of the bar is visible beyond the far guide. Those sight lines were checked in the full assembly. The visible end alone cannot distinguish the two conditions. [Visibility check](backout/sight.json)

## Vibration and a physical trial

An independent beam model used the finished STEP cross-sections to estimate movement of the spring tooth under acceleration at its root. With an illustrative modulus of 1 GPa and density of 1 g/cm³, low-frequency movement was about 0.0008 mm per g. At the modeled 519 Hz first bending mode, it rose to 0.008–0.020 mm per g for assumed damping of 5–2%. This covers the isolated spring under a prescribed input. Actual acceleration, material properties and damping are unknown. A blow to the button, flex in the guide, print error or wear can remove engagement in other ways. [Calculation and limits](vibration/results.txt)

The independent reviewers supported a physical trial of the revised joint. The four pieces for that trial are the [middle shell section](integration/exports/middle-shell-coupon-local.stl), [handle section with both guides](integration/exports/middle-handle-coupon-local.stl), [middle tongue](tongues/bottom-middle-tongue-local.stl) and [relaxed slider](parts/exports/slider_relaxed.stl). They are CAD meshes in assembly coordinates. Orient and slice them as separate print objects. The cut edges make this specimen suitable for fit, hand operation and retention screening. It does not reproduce the stiffness of the complete shell.

On the specimen, watch the tooth spring back after closing, verify the crown over the bar, mark the bar’s closed position and try to withdraw it without pressing. Repeat after opening and closing it and after jolts with the opening direction facing down. Check that a thumb can release it deliberately and that the keeper catches it when open. The complete assembly still needs representative repeated-operation tests under load for bar migration, loss of tooth engagement, cracking or growing play. No physical print, vibration exposure or endurance test was performed.

## Reproducing the study

The project sources and the original CC BY-NC-SA attribution apply to the derived geometry. [Attribution](../ATTRIBUTION.md) · [Input November model](../handle-and-assembly-fit-study/README.md)

The latch and tongues were modeled with FreeCAD and Open CASCADE. The mesh integration used Manifold3D 3.5.5, Trimesh 5.2.2, NumPy and SciPy. Start from a copy of this study and the sibling project inputs. The subdirectory instructions reproduce the solids and the focused checks. With the FreeCAD Python environment and those mesh packages available, these commands rebuild the relieved shell, fused handle, assembled GLB and two middle fit samples. Run them in this directory.

```sh
python parts/make_latch.py
python tongues/build_tongues.py .. tongues
python integration/relieve_rear.py .. integration/exports
python integration/build_assembly.py .. .
python integration/check_fingers.py .. .
python integration/check_grip.py .. .
python tongues/check_bearing.py .. tongues integration/exports/rear-collar-relieved-world-mm.stl
python vibration/check_finger.py parts/exports
```

The existing five-plate project still contains the October Revision C components. The CAD from this study has not been sliced or promoted to that project.
