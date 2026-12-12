# Handle fasteners and assembly fit | November 21, 2026

**Use three metal shoulder-screw assemblies for the lower handle. Give each exterior washer two flat bearing surfaces formed in the handle.** The five original Revision C print plates supply the three different curved adapters and the handle. The printed bores are smooth. The mating threads and locking insert come from the real M4 locking nuts.

[Open the combined 3D fit study](combined-fit-study.glb) · [Inspect a cutaway of the middle receiver at washer contact](receiver/bottom-middle-seated-witness.glb) · [Whole-assembly interference and washer checks](combined-check.json)

![Section showing printed parts alone and the same joint with hardware](handle-section.png)

## What is required to attach the handle

| Required part | One mount | Whole handle | What it does |
|---|---:|---:|---|
| Site-specific curved keyed adapter | 1 | 3 printed | The curved base seats inside the shell. The key passes through the shell and the handle. The adapter has a smooth bore. |
| D5 × 20 shoulder screw with an 8 mm M4 threaded end | 1 | 3 supplied separately | The plain shoulder sets the metal stop. The M4 end takes the nut. |
| Wide M5 inner washer, nominal 5.3 × 15 × 1.2 mm | 1 | 3 supplied separately | Bears beneath the screw head against the flat face of the printed adapter. |
| Heavy M4 outer washer, nominal 4.3 × 12 × 1.6 mm | 1 | 3 supplied separately | Its bore catches the shoulder. Its outer edge spans the opening in the handle. |
| M4 locking nut, nominal 7 mm across flats and 5 mm high | 1 | 3 supplied separately | Engages the screw thread and retains the outside washer. |

The reinforced collar belongs to the shell itself. The earlier ordinary-bolt option needed a separate compression sleeve. The selected screw supplies that function through its integral shoulder. The older loose outer pad and the original split-clip keeper belong to different joint designs. A generic M4 machine screw is mechanically different. Use the [hardware drawings and dimensions](../design-b/README.md) in the dated design record to identify the actual stack. The assembly GLB depicts all twelve metal parts. Neither the five-plate 3MF nor the coupon supplies any of them. The bolt and nut in the GLB have smooth reference surfaces at the nominal thread diameter. No household inventory or actual thread engagement was verified.

**Removing the locking nut changes the outcome.** With the nut removed and both washers left in place, the screw could withdraw 33 mm into the chamber at every station. The sampled meshes cleared the adapter by 6.24 mm at the end. The largest sampled overlap during withdrawal was less than 0.00005 mm³. With real thread engagement assumed, the nut retains the outer washer. That washer then reaches the handle after just 0.631 / 0.631 / 0.643 mm of inward movement at the front / middle / rear. The illustration shows the original C stack. The travel measurements use the combined revised assembly. [Removal study](locknut-removal.json)

## Why change the handle surface

The outside of the original clip receiver slopes away from the washer. Even a washer within the specified tolerance can meet the thin tip of the printed key first. Adding a separate 1 mm pad to this stack would consume more than its original 0.74–0.76 mm travel to the handle. Shortening the key changes contact order but leaves two sloping surfaces. Enlarging the washer increases projected coverage, yet does not level those surfaces. A commercial 16 mm M4 washer we checked is also just 0.87 mm nominal thickness versus 1.6 mm on the selected heavy washer. A substitution changes the washer bending problem. [Accu heavy M4 specification](https://www.accu.co.uk/metric-flat-washers/63172-HDTW-M4-A2) · [Accu 16 mm M4 specification](https://www.accu.co.uk/metric-flat-washers/391841-HAFLL-M4-A2) · [Original receiver comparisons](receiver/existing-receiver-comparison.json)

The revised handle adds **two flat strips of material** to the receiver at each bolt. The six strips form part of one closed handle and add about 54 mm³ of plastic in total. The original key, inner adapter and two purchased washers still fit. The new material clears the key's insertion envelope by 0.50 mm per side. In the combined assembly the flat seat stands 0.157–0.169 mm above the key and leaves 0.631–0.643 mm of nominal movement. Across the modeled 11.3–12.0 mm washer diameters and sampled offsets out to 1 mm, the two sides together provide **15.0–22.1 mm² of flat projected support**. Both sides still have material under the washer in the worst sampled position. The loose washer can tilt and the printed handle can deform. These areas establish geometric seating opportunity. [Receiver model and 153 seating cases](receiver/receiver-seat-results.json)

## Other changes tested in the combined model

| Interface | Best modeled option | What the model shows |
|---|---|---|
| Rails and shell steps | Move both rails 0.30 mm toward the outlet and the rear shell 0.12 mm toward it, registering the fasteners and rear module with their mates. | All six rail-to-shell intersections clear. The smallest rail/shell gap is about 0.021 mm. This resolves the original nominal collisions without cutting 2 mm from either rail. The small remaining gaps give limited manufacturing margin. |
| Shell seams | Relieve the inside of the middle and rear sockets using the preceding lip expanded radially by 0.25 mm. Preserve the exterior rail seats. | The shortest distances between the two ring pairs increase from about 0.011 to **0.159 mm**. A combined 0.10 mm transverse and 0.10 mm axial seating error still clears in eight sampled directions. Increasing either error to 0.15 mm with the other at 0.10 produced a collision. Minimum sampled through-wall at the relieved area is about 1.20 mm. |
| Three upper shell pins | Use one curved underside for the heads of all three pins. Preserve the original split arms and barbs. | The heads clear the three curved shell seats. In the registered assembly the flexible arms must still bend. The kinematic study finds seated arm deflections of 0.03–0.43 mm and entry displacements up to 0.94 mm per arm. Each modeled seated arm catches the rail on 0.05 mm of reverse travel at its assumed deflection. The combined scene displays these flexed shapes. The separate relaxed pin is the manufacturing shape. |
| Sight axle | Rotate the existing axle a quarter-turn about its shaft. In the candidate, trim only the shaft to a 2.40 mm radius while retaining the head and barb. | Rotation alone removes the head/fork conflict. Trimming the shaft gives about 0.098 mm minimum sampled radial clearance. The barb still catches between 0.50 and 0.60 mm of reverse travel. Sampled minimum shaft area falls 8.3%. This check covers the deployed sight; earlier fold-path interference remains. |
| Central diaphragm cap | Give the cap a 0.50 mm, 45° entrance chamfer. Keep the distal snap. | At the modeled 0.05 mm flange gap, rigid cap/ring overlap falls from 1.013 to 0.018 mm³. At 1.5 mm withdrawal the modeled catch still engages. The chamfer also shortens the last portion of withdrawal contact. |
| Rear ring, diaphragm and elastic clip | Keep their current geometry as the starting point. | The rear ring has about 0.10 mm radial clearance. At an assumed 25 µm per ply, one ply leaves 0.075 mm and four plies use the entire nominal gap. The clip has a sampled opening of 0.370 mm. Growth of 0.10 mm per face would leave 0.170 mm. Actual film and printed dimensions determine real seating. |

[Rail and slot checks](registration/registered.json) · [Socket allowance study](registration/socket-relief.json) · [Socket wall sections](registration/socket-wall.json) · [Combined offset sensitivity](registration/socket-sensitivity.json) · [Upper pin flex](pins/registered-upper-pin-flex.json) · [Axle comparison](pins/axle-world-options.json) · [Film and snap study](film/README.md)

## Reading the model

The GLB is an assembled rest-pose study in metres. Source analysis and STLs use millimetres. The original C Bambu projects still contain the October meshes. The revised geometries here have not been sliced as a complete new build. The 29 rigid components plus five schematic film/elastic objects account for 34 scene nodes. After reopening the final GLB and checking all 406 rigid pairs, the only common volume above 0.001 mm³ was 0.0183 mm³ at the centre snap. The three upper pins are shown in explicitly assumed seated deflections. The original relaxed pin shape would interfere at the barbs. A rigid overlap volume does not predict retention force.

The head and nut need real threads, a square shoulder stop, and a locking insert that fully engages. The metal must be checked with the actual washers because their chamfers, the shoulder transition and the insert are simplified in the reference model. Printed strength, actual springback, comfort, sealing and life under repeated use remain unverified. Re-slicing and checking the actual hardware/fit coupon would be the next manufacturing work.

## Reproduction

Baseline input is this project's Revision C at commit `36ff8fb8e50bd112944008796ed3ea7c8d5caed5`. Use a disposable copy when rebuilding. The Python geometry tools use NumPy, Trimesh and Manifold3D. The washer support study also uses Shapely. Matplotlib draws the section. The combined audit used Trimesh 5.2.1 and Manifold3D 3.5.5. Project original and derivative geometry from egordv retain CC BY-NC-SA 4.0. [Attribution](../ATTRIBUTION.md)

The subdirectories preserve the geometry sources, comparative calculations and the input meshes used by the combined study.

- **Registration.** Run `rail_fit.py`, `registered.py`, `clearance_budget.py`, `socket_relief.py`, `socket_wall.py` and `socket_sensitivity.py` with `--root PROJECT_ROOT`.
- **Receiver.** Run `compare_receiver_seats.py PROJECT_ROOT OUTPUT_DIR` and `compare_existing_receiver.py PROJECT_ROOT OUTPUT_DIR`. Use the receiver subdirectory of a disposable study copy for the output.
- **Pins.** Run `check_pins.py PROJECT_ROOT`, `upper_and_retention.py PROJECT_ROOT`, `axle_options.py PROJECT_ROOT` and `flex_registered.py PROJECT_ROOT`. The last uses the registration records and the shared relaxed pin.
- **Film and cap.** Run `fit.py PROJECT_ROOT` for the sensitivity tables and `cap_chamfer.py PROJECT_ROOT OUTPUT_DIR` to produce the cap solid.
- **Whole assembly.** Run `combine.py PROJECT_ROOT STUDY_DIR` to write and reopen the GLB, check each of the 406 rigid pairs and section the revised washer seats. Run `remove_locknut.py PROJECT_ROOT STUDY_DIR` for the withdrawal comparison. Run `handle_section.py PROJECT_ROOT OUTPUT.png` to recreate the labeled section of the original C joint.
