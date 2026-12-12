# Flanged handle tongues

Use one tongue at each named station. All native, STEP and STL models use the existing adapter frame in millimetres. Local X follows the shell toward the back, Y crosses the grip, and Z points outward. Apply the station matrix in `design-c/joints/lower-assembly.json` and then the corresponding adapter translation in `handle-and-assembly-fit-study/registration/registered.json` to place a part. The flat inner face is at local Z −7.30 mm. Adding 7.30 mm to Z puts that face on a horizontal print bed. Toolpaths, bridging and layer adhesion require separate evaluation.

With the shells already nested, bring each tongue through the open rear, seat it outward and hold it while closing the external bar. Bench support allows the far side to stay accessible. Open the bars while supporting the assembly and catch each loose tongue inside. The flanges have no spring catches.

## Section dimensions

The 30 × 22 mm inner flange and rounded 15.0 × 7.4 mm key come from each station’s source adapter. A solid core fills the entire former screw bore. The 13.2 × 6.8 mm extension fits within the lower key outline. Its tip at Z 18.4 has a 2.5 mm chamfer at both axial ends. The crossbar passes through an 8.0 × 4.5 mm rounded window from Z 11.5 to 16.0. A nominal 7.0 × 3.5 mm rectangular bar has 0.5 mm clearance on each side, including the 0.5 mm radius corners.

The roof is 2.4 mm thick over the bar window. Each side web has 2.6 mm axial width on the post centreline through the main part of the window, tapering to 1.0 mm at the rounded outer Y faces. The two webs together contain 33.2 mm² in a cross-section halfway up the window. The middle post’s enclosing chamfered prism clears the study’s reference hand ellipsoid by at least 1.17 mm. Individual hand sizes and the operating finger require a physical check.

## Mating flange and capture

The three mounting solids have zero volume overlap with their respective registered shell meshes. Outward first contact occurs after 0.164 mm at the front, 0.154 mm at the middle and 0.163 mm at the rear. A rigid outward pull on a perfectly located bar would first take up its 0.50 mm roof gap, giving about 0.65–0.66 mm total take-up before the flange seats. Guide clearance, rocking and deformation can change assembled play.

The rear tongue has a second bearing contour that follows the cut portion of the rear reinforcement. Before that change, only 245 mm² of the original 536 mm² conical land could bear on the ideal relieved collar. Its centroid was 8.83 mm behind the key centre. On the revised exported meshes a 0.10 mm pitch grid samples 535 mm² of projected land outside the collar aperture. The front half shows a 0.200 mm axial gap. The rear half ranges from 0.163 to 0.260 mm. Both halves are close enough to approach contact during seating. These are geometric gaps, and actual pressure distribution, strength and service life require a printed specimen.

## Reproduce

Run `build_tongues.py PROJECT_DIRECTORY OUTPUT_DIRECTORY` with FreeCAD Python, NumPy and SciPy to rebuild the native FreeCAD feature trees, STEP files, STLs and tongue checks. Run `check_bearing.py PROJECT_DIRECTORY OUTPUT_DIRECTORY RELIEVED_REAR_STL` with Manifold3D, NumPy and Trimesh and the sibling integration mesh reader to repeat the ray grid, solid interference and first-contact checks. The bearing check hashes the evaluated tongue meshes. The FreeCAD trees expose the additive key, post, optional relief-matched rear land and subtractive window; the Python source owns all dimensions.

Derived from egordv’s [Air Vortex Cannon](https://makerworld.com/en/models/442826-air-vortex-cannon#profileId-348811) and the project’s station-specific Revision C keyed adapters. These derivatives retain [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
