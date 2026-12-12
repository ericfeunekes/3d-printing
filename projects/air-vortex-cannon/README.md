# Air-vortex cannon

**[Start with the tests in order](original-build/README.md#tests-in-order)** · [Assembly instructions](original-build/README.md#assembly) · [First use](original-build/README.md#first-use)

This is egordv’s original full-size air toy. It uses 17 printed pieces, four light rubber bands and a flexible bag. The Bambu Studio projects are set up for PETG on the X2D’s left 0.4 mm main nozzle. Print one plate at a time.

| Print next | Check before continuing |
|---|---|
| [Clip check](original-build/Clip%20check.3mf) | At least one clip seats, holds and releases without damaging the joint. |
| [Air toy](original-build/Air%20toy.3mf) plates **2 and 3** | The middle and rear seat evenly and pass the tilted entry test. |
| Plate **1** | The front and middle pass the same tests. Both seams seat together. |
| Plate **4** or the [sideways substitute](original-build/Plate%204%20-%20sideways%20clips.3mf) | Use the winning clip orientation. Check all six slots and rear clip access before cutting the bag. |

The three projects have been sliced locally. Physical fit, retention and play remain untested. The earlier hardware and latch studies below are alternatives if the original clips prove unreliable.

<details>
<summary>Earlier alternatives · Revision C with metal hardware and the printed slider study</summary>

![Selected C assembly](design-c/presentation/selected-cutaway.png)

## Printed handle latch tested in CAD

The [printed lock study](printed-handle-lock/README.md) includes all three flanged tongues, the fused handle, captive sliders, a [motion animation](printed-handle-lock/visual/latch-motion.gif) and [the complete assembled model](printed-handle-lock/integration/exports/all-three-locks.glb). The revised catch passed nominal assembly and backout checks. A bar can click closed above an unseated tongue. Inspect the crown above the bar at each mount. The middle-joint fit sample is the next physical trial.

## Hand assembly and a hardware-free handle

The [November 24 assembly study](assembly-access-study/README.md) checks how the shells enter one another, which tools and hand positions can reach all three mounts, and whether an externally operated printed crossbar fits. It recommends trying the rear seam and middle handle lock before buying the metal hardware or printing the complete assembly.

## Handle hardware and November fit study

The five-plate Revision C project supplies the three curved adapters. To attach the handle, supply three D5 × 20 shoulder screws with an 8 mm M4 threaded end, three wide M5 inner washers, three heavy M4 outer washers and three M4 locking nuts.

The [November fit study](handle-and-assembly-fit-study/README.md) and [assembled comparison model](handle-and-assembly-fit-study/combined-fit-study.glb) show a candidate with flat washer seats formed in the handle, relieved shell sockets, and revised pin and cap fits. The Bambu projects below use the October geometry.

## Revision C work

- [Design choices, rejected handle movement and proof limits](design-c/README.md)
- [Editable Bambu Studio 3MFs: full build and fit coupon](design-c/manufacturing/README.md)
- [Selected individual print files and quantities](design-c/joints/print/README.md)
- [Small actual-interface fit coupon](design-c/joints/fit-coupon/README.md)
- [Selected 3D assembly](design-c/presentation/selected-rest.glb)
- [Independent review](design-c/review.md)
- [CAD/rebuild environment](design-c/ENVIRONMENT.md)

The fit coupon is the next physical check, after actual hardware and slicer inspection. It is not a strength specimen. No print, purchase or printer change has been performed.

## Bambu Studio files

The October Revision C projects live in `design-c/manufacturing/`:

| File | Contents |
|---|---|
| [air-vortex-cannon-revision-c.3mf](design-c/manufacturing/air-vortex-cannon-revision-c.3mf) | Complete selected build: 17 printed parts on five plates. |
| [revision-c-fit-coupon.3mf](design-c/manufacturing/revision-c-fit-coupon.3mf) | Separate fit trial: shell coupon, receiver coupon and front adapter on one plate. |

Open either **as a project** in Bambu Studio 2.8.2 or later. Embedded settings target **Bambu Lab X2D, 0.4 mm nozzle, Textured PEI Plate and Generic PLA**. Keep scale at 100% and retain the supplied orientations. The [manufacturing handoff](design-c/manufacturing/README.md) owns the detailed layer/wall/infill/support/brim settings, plate previews, rebuild instructions and verification limits. Settings are proposed; confirm the actual spool and inspect the slice before a physical trial.

</details>

## Asset map

| Location | Role |
|---|---|
| [Original mesh inventory](source/egordv/mesh-inventory.json) | The 17 immutable original meshes and inventory. |
| [Assembly recovery](assembly-study/README.md), [original mechanism](ancillary-study/README.md) | Source assembly, coordinates and evidence. |
| [Revision C](design-c/README.md) | Metal handle connections, exports, fit coupon and studies. |
| [Revision B](design-b/README.md), [fastener alternatives](joint-study/README.md) | Previous six-joint candidate and native fastener studies; preserved history. |
| [Revision A](revision-a/README.md), [its challenge review](review-revision-a/review.md) | Earlier keeper experiment and the findings that prevented its promotion. |
| [Earlier loads](load-study/README.md), [usage](usage-study/README.md), [views](presentation/README.md) | Earlier studies/presentation and helpers used by current scripts. Their READMEs identify scope. |

[Import manifest](import-manifest.json) hashes the preserved asset copy. The original package manifests are historical evidence. Duplicate ZIP bundles, caches, unmanifested development leftovers and B's large optional HTML viewer were not imported; native 3D models and static views remain available. Existing internal paths are intentional so the reviewed relative-path code and records continue to work.

The rejected optional handle's oriented mesh is retained with its study, outside the selected print set. Historical review links containing `filename:line` use the original local viewer's line notation; browse the named file and line in GitHub. The old presentation's `usage-results.json` link names a superseded development result; its current accepted predecessor is [recommended-usage-results.json](usage-study/recommended-usage-results.json), while C's own current results are [here](design-c/usage/usage-results.json).

## Local modeling setup

Use Python 3.12 with the [tested project dependencies](requirements.txt) in a local virtual environment. Dependencies are not installed or bundled in Git. From this project directory, the Revision C scene can be rebuilt with:

```sh
python design-c/assembly.py
```

Read the owning study instructions before rebuilding numerical evidence. Work in a disposable copy for fresh calculations; historical output/rebaseline records must remain intact. Old absolute task-workspace or Python/FreeCAD paths in preserved notes describe the preparation machine, not portable setup commands. The current geometry scripts derive their asset paths from the project directory; `/tmp/vortex-manifold` is an optional preparation fallback when Manifold is not installed normally. Gmsh/CalculiX are optional dependencies for replaying the old washer FEA, not for viewing the current CAD.

The original target printer was a Bambu Lab X2D, 0.4 mm nozzle, with a verified 256 × 256 × 260 mm bare main-hotend envelope. That is context for this project, not a global default for future builds. The [October Revision C Bambu projects](design-c/manufacturing/README.md) include proposed X2D/0.4 mm/PLA settings and passed local toolpath generation. Actual spool/plate confirmation, support-removal inspection and physical fit/strength remain outstanding.

## Sources and history

[Attribution and license](ATTRIBUTION.md)

CAD/assets are maintained in this repository after the 2026-10-26 import. Original task-workspace copies remain recovery/history; no originals were moved or deleted. Old local links within historical evidence are dated provenance.
