# Assembling the shell and handle by hand

**Prototype a printed handle lock before buying the twelve metal pieces.** The shoulder screws give the existing design a positive stop and a locking nut. A broad printed tongue and a sliding bar could give a person a visible lock they can close from outside. The physical comparison should start at the middle mount, where space around the grip is tightest.

## Put the shells together first

Both seams have a lip that clears its socket once seated. Pushing the larger shell straight over the smaller shell from the narrow end makes those lips cross. At a 30° section, the lip radius exceeds the entering socket radius by up to 2.90 mm at the front seam and 2.50 mm at the rear seam. A print might flex enough to snap over. The mesh gives no insertion force. [Sections and measured offsets](seams.txt)

![Front seam during straight insertion and after seating](shell-insertion.png)

The more practical direction is to feed the smaller shell nose-first through the larger shell’s wide back. Use bare shells so fasteners and rails stay out of their path. I would seat the middle in the rear, then feed the front through both. The front clears the rear by at least 10.31 mm and the middle by 0.21 mm over that motion. The remaining obstruction is the inner reinforcement under the rear handle mount. Two millimetres before seating, the middle lip intersects that reinforcement by 1.32 mm at the bottom. [Full straight-path bounds](nose-first.txt)

Tilting the middle section clears some individual poses. At the lower collar crossing, the opposite side can hit the socket entrance. The sampled offsets and tilts did not establish a hand-assembly route through the existing rear shell. [Tilt checks](tilt.txt)

One modeled change trims the inward face of that reinforcement just enough for the middle lip to pass. The ideal cut stays inside the original rear shell wall and leaves a lower bound of 0.19 mm radial clearance over the complete middle-shell insertion. At the worst observed crossing, about 0.81 mm of added reinforcement would remain inward of the original inner wall. The curved adapter bears on that reinforcement, so the lost bearing area, printed tolerances and retention still matter. This is an evaluated cut envelope. The existing meshes and printer plates retain their previous geometry. [Cut calculation](check_relief.py) · [Clearance after the proposed change](relief.txt)

## What the assembler can reach

| Handle station | Screw head from the open back of the assembled body | From the back edge of its own section |
|---|---:|---:|
| Front | 198 mm | 25 mm |
| Middle | 115 mm | 30 mm |
| Rear | 67 mm | 67 mm |

The bare rear opening is about 241 mm across. The front outlet is 110 mm across. The right-hand column is useful for handling an individual part. Fitting a protruding key to a loose shell before nesting changes the insertion path.

For the metal version, support the shell and handle on the bench with both sides of the mount accessible. Keep the rear clamp and diaphragm off. From inside, seat one adapter with its screw and inner washer. Hold the head while the other hand fits the outside washer and starts the nut. Start all three before tightening so a misaligned mount is easy to spot. Hold a 2.5 mm L-key still inside with its long leg pointing back, and turn the nut from the side with a thin 7 mm ring wrench. Fit the upper rail pins while the back is open. Complete the membrane and elastic attachment after interior fastener work.

I checked a fingertip, palm and forearm envelope reaching directly to the heads. I separately checked an L-key with 112 and 18 mm legs, an 82 × 42 × 92 mm hand envelope, and a trailing forearm entering from behind. All three paths clear in the registered model for the chosen posture. On the outside, the modeled 12 mm diameter socket alone clears at every station. Its 30 mm diameter driver handle and the user’s hand hit the grip at the middle station. A thin ring wrench, entering from the side, clears there and at the other two stations at seven sampled positions over a 30° turn. The modeled wrench has a 14 mm outside head diameter and 4 mm head thickness. [Access results](checks.txt) · [Wera L-key dimensions, 05021610001](https://www.wera.de/en/tools/950-l-l-key-metric-chrome-plated)

The nut can be started before the L-key is engaged. The support on the bench frees the two hands for those two jobs. The model checks space for reaching, holding and repositioning tools. Actual finger dexterity, starting a thread while holding loose parts, tool engagement, visibility and snap-in effort still need a person with the parts.

## Handle alternative without purchased hardware

Use one broad flanged tongue through each reinforced shell opening. Its inner flange spreads the outward pull over the shell and its rectangular stem locates the handle. Fit the tongues after nesting the shells. Small retaining features would keep each tongue in place while the handle goes on. The handle approaches all three tongues from outside on their common axis. Slide a captive bar sideways through each tongue until the tip appears in the far guide. The two guides support the bar. A detent would keep it closed and end stops would keep it on the handle when opened.

![Open and closed printed handle lock at one station](printed-handle-lock.png)

The 100 mm approach of the existing handle over all three proposed tongue extensions clears the handle mesh at each station. The bar’s 16 mm side travel and a thumb-tab envelope clear the existing rigid parts. The square front corner of the middle tongue slightly enters the reference gripping hand. Operating that slider also puts the adjusting finger into space occupied by the gripping hand. Round or recess the middle tongue and operate the sliders with the shell on a bench. The guides, detents, stop details and printed strength still require design and a physical trial. [Envelope check](check_access.py) · [Results](checks.txt)

Compared with the original split pin, the printed crossbar would carry the handle load across two supports. Only a small detent needs to flex. The remaining failure points include the tongue around the cross-hole, the bar, its guide roots and the shell around the reinforced slot. A printed screw and nut would still require threading and counterholding, and the earlier printed thread sample had no demonstrated resistance to backing out. Fusing the entire handle to the front shell would remove one joint while leaving the other two and a large printing overhang. [Earlier joint comparisons](../joint-study/README.md)

**The two physical trials I would make first** are a full-diameter rear seam pair including the interfering lower collar, and a middle handle receiver including the adjacent grip, tongue and captive slider. For the seam, try inserting and removing the nested section by hand. For the handle, check that one person can align it, close the bar, see its tip, lift the unloaded assembly and deliberately release it. Use a representative load-bearing specimen to compare retention, repeated loading, permanent play and layer cracking with the metal joint. A cutaway can establish access and fit. Strength and service life remain open.

## Reproduce the geometry checks

The inputs are the registered November fit-study GLB (SHA-256 `be625bd3b752ba684c9d7a37c9b78196ae0488dedfd57d9dbaaec5aa1ee22cee`), its three shell inputs and the Revision C joint datums. The source project attributes the original geometry to egordv. [Fit study](../handle-and-assembly-fit-study/README.md) · [Attribution](../ATTRIBUTION.md)

From the air-vortex-cannon directory, run the following with a Python environment containing NumPy and SciPy. The access check works in world millimetres after applying GLB node transforms. It tests fixed or swept convex envelopes against actual triangles. Parts intentionally contacted by the working end of a tool are excluded for that interaction. The two seam directions have separate calculations. The cut-envelope check credits only the material removed by the ideal cut.

```sh
python assembly-access-study/check_access.py .
python assembly-access-study/check_seams.py .
python assembly-access-study/check_nose_first.py .
python assembly-access-study/check_relief.py .
# Optional sampled tilt study also uses VTK.
python assembly-access-study/check_tilt.py .
```
