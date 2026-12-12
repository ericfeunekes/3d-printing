# Whole-assembly motion checks

The seated handle and all three locks can be assembled in the registered triangle model. With the nested shells supported and the rear opening accessible, seat the handle with the sliders open. Reach through the rear opening to install the front tongue, then close its slider. Repeat at the middle and rear. The model checks the part paths with each preceding tongue and slider in place. A scrap print is needed to judge hand access, insertion force, clearance after printing and retention under load.

| Solid clearance, mm | Front | Middle | Rear |
|---|---:|---:|---:|
| Tongue over its entire 35 mm outward insertion through the nested shells | 0.16360 | 0.15310 | 0.16194 |
| Tongue during inward approach of handle and open bars over 100 mm | 0.15835 | 0.21431 | 0.30000 |
| Slider against the actual fused handle in the locked pose | 0.05000 | 0.05000 | 0.05000 |

All three bars clear their tongue windows through 16 mm of translation. In the prescribed release, press the button, move 6 mm, release the button, and move the final 10 mm to the stop. This path is reversible while deliberately operating the button. The supplied latch study separately tests the ramp-closing motion. The zero clearance at the fully open endpoint is the intended stop.

At each station, forcing 1 mm of handle withdrawal with the slider closed produces 23.80 mm³ of geometric interference at the tongue roof. A relaxed 1 mm slider-opening displacement and a 1 mm overtravel beyond the open stop also interfere. The bars can close outside the tongues when the handle sits 8 mm short of seating. Check the bar crosses the actual tongue and check retention. The geometry describes rigid contacts and prescribed flexed shapes. Printed force, springback, wear, dimensional error, grip comfort and load capacity remain unmeasured.

## Reproduce

Run the commands below from the printed-lock study directory, using Python with manifold3d, trimesh, NumPy, SciPy and FreeCAD's Part module. Set PROJECT to the air-vortex-cannon project directory and PYTHON to the interpreter. On the original Mac, FreeCAD's Python was used with its Resources/lib directory and the manifold3d/trimesh install on PYTHONPATH.

```sh
"$PYTHON" verification/check_locks.py "$PROJECT" . tongue --report verification/tongue.json
"$PYTHON" verification/check_locks.py "$PROJECT" . latch --report verification/latch.json
"$PYTHON" verification/check_locks.py "$PROJECT" . assembled --report verification/assembled.json
```

The script loads the registered November scene, updated relieved rear shell, actual fused handle, flanged tongue meshes, and the relaxed and fully pressed sliders. The moving triangle solids are checked by volume intersection. For each linear translation the script unions the original solid with the prisms of all forward-facing triangles over the full displacement. For the larger handle-to-shell route, a midpoint distance bound with adaptive subdivision certifies the interval. The test for intermediate button deformation bounds material displacement in successive 0.25 mm beam sections using the prescribed displacement law. The 0 and 6 mm positions are the states where the user changes button pressure.

The rear closure and diaphragm are absent during the assembly checks, matching the proposed order. The reported routes use nominal rigid orientations. Each report records model checksums, individual expected outcomes and measured results. Positive controls include a thin mid-stroke obstruction and a fully contained body. A through-hole control checks that the swept volume preserves holes.
