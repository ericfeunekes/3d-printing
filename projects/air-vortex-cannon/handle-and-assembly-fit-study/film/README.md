# Diaphragm attachment fit study

The lower-interference candidate uses a 0.50 mm internal 45° lead-in at the entrance of the centre cap. Keep the stock perimeter ring and elastic clip dimensions for the first assembly. The centre cap is supplied in the original Revision C rest assembly frame, in millimetres. The wider end of the new lead-in meets the male root when the cap seats.

## Centre cap

The source cap has a nearly straight bore at its entrance, while the source male projects through a rounded root. Under the original assumed 0.050 mm face gap, the largest sampled radial overlap near this root is 0.284 mm. Analytically modeled 0.25, 0.40 and 0.50 mm 45° lead-ins reduce that maximum to 0.043, 0.0048 and 0.0021 mm respectively. With dry flange contact the respective maxima are 0.247, 0.097 and 0.0012 mm, compared with 0.498 mm stock. The 0.50 mm candidate covers both seating scenarios. The sensitivity includes 36 azimuths, an axial sample every 0.05 mm and added near-face probes.

The export of the actual cut is a single closed solid of the stock genus. At the 0.050 mm face gap, full-mesh rigid intersection with the stock male falls from 1.012674 to 0.018253 mm³. At 1.5 mm of coaxial rearward movement from this pose the stock and new cap overlap the male by 7.699282 and 7.694890 mm³ respectively. Nearly all this intersection is beyond the changed entrance. At 5.5 mm of movement the new cap is clear and the stock cap still intersects by 1.097247 mm³. The modification preserves an early geometric catch and shortens the final portion of rigid interference. Overlap volume cannot predict withdrawal force or fatigue life.

A 0.20 mm stack between the flange faces leaves about 0.076 mm of radial interference further along the seated male, even with the new lead-in. The same thickness wrapped radially around the snap instead of cut clear can consume additional radial clearance. The model treats the axial and radial thickness terms independently. Real compressed wrinkles, friction, load transfer and tears require actual film properties.

## Rear clamp

At the seated rim, computed bare radial gap is 0.09997–0.10003 mm across the sampled C geometry. The table shows the remaining nominal radial gap for flat local film plies. Values below zero require displacement of the film or printed parts.

| Assumed ply thickness | 1 ply | 2 plies | 4 plies |
|---|---:|---:|---:|
| 0.015 mm | +0.085 mm | +0.070 mm | +0.040 mm |
| 0.025 mm | +0.075 mm | +0.050 mm | ~0.000 mm |
| 0.050 mm | +0.050 mm | ~0.000 mm | −0.100 mm |

Subtract a further 0.100 mm from any table entry under a hypothetical combined 0.100 mm tighter radial fit. European Commission bag-wall thickness categories give context for the 15–50 µm scenarios. The project bag is unspecified. [EU Directive 2015/720](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=celex%3A32015L0720)

The bead's largest radius is 121.814 mm and the sampled lip radius is about 120.583 mm. For the one-ply 0.015 mm to four-ply 0.050 mm scenarios, an ideal uniformly expanding lip would need 1.03–1.19% change in circumference to pass the rigid bead. If all accommodation occurs in the bead instead, the corresponding ideal circumference contraction is 1.02–1.17%. Real rings can share deflection, tilt or ovalize. These kinematics cannot establish localized material strains. A persistent single ply preserves more of the original seating margin. A change to the sleeve alone can shift the running gap, but would also change film support and centring. Ring seating pressure and slip force have not been established.

## Elastic clip

The modeled mouth stays open in the stock shape. Across five Z planes the minimum sampled opening along source Y in the overlapping lips is 0.370 mm. Assumed symmetric growth of 0.05, 0.10, 0.15 and 0.20 mm per face leaves +0.270, +0.170, +0.070 and −0.030 mm, respectively. This is a directional closure comparison. It does not bound the shortest oblique gap throughout the gate or predict a particular printer's dimensional error. Widening the mouth also enlarges the unloaded escape path. The geometry gives no reason to widen it until the actual printing process or fitted loop calls for a change.

## Reproduction

Run from this folder. Supply the owning air-vortex-cannon project as PROJECT_ROOT and a fresh output file or folder. The sensitivity calculation uses the Python 3 standard library. The Boolean and exporter use NumPy and Manifold3D.

```sh
python3 fit.py PROJECT_ROOT > results.json
python cap_chamfer.py PROJECT_ROOT OUTPUT_FOLDER
```

The first script records all source hashes and sampling assumptions. The second loads the original male and cap through the assembly transforms and writes the candidate STL together with cap-chamfer.json. Its checks reopen and test the exported solid, evaluate the seated fit, and compare axial removal with the stock cap at 20 positions. Source geometry belongs to egordv, CC BY-NC-SA 4.0. [MakerWorld source](https://makerworld.com/en/models/442826-air-vortex-cannon#profileId-348811)
