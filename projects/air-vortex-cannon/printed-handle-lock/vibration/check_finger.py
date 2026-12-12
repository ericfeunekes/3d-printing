"""Transverse acceleration of the released-from-contact spring finger, station-local mm.

Run with FreeCAD's Python, NumPy and SciPy. Optional argument is an export
directory containing slider_relaxed.step and guide_positive.step. Material
values are normalized examples. This is a linear, fixed-root Euler-Bernoulli
beam with consistent mass, no guide contact, no axial preload and no damping
identification. The assembled receiver, slider body and joints are rigid.
"""
from pathlib import Path
import sys
import FreeCAD as App
import Part
import numpy as np
from scipy.linalg import eigh, solve

DEFAULT = Path(__file__).resolve().parents[1] / "parts" / "exports"
ROOT = 9.0
FACE = 20.85
END = 25.8
MODULUS = 1000.0  # N/mm², normalization
DENSITY = 1e-9  # tonne/mm³, normalized to 1 g/cm³ (tonne = N s²/mm)
G = 9806.65  # mm/s²


def assembly_matrices(shape, maximum_step):
    # Put nodes at the root, section changes, retaining face and free tip.
    limits = [ROOT, 17.6, 20.25, FACE, 23.65, END]
    nodes = [ROOT]
    for lower, upper in zip(limits, limits[1:]):
        count = int(np.ceil((upper - lower) / maximum_step))
        nodes.extend(np.linspace(lower, upper, count + 1)[1:])
    count = 2 * len(nodes)
    stiffness = np.zeros((count, count))
    mass = np.zeros((count, count))
    volume = 0
    for i, (lo, hi) in enumerate(zip(nodes, nodes[1:])):
        h = hi - lo
        # z>=13 separates the flexible arm from its lower rigid stop.
        cutter = Part.makeBox(18, h, 8, App.Vector(-9, lo, 13))
        pieces = shape.common(cutter).Solids
        if len(pieces) != 1:
            raise ValueError(f"Expected one solid spring section at {lo}..{hi} mm")
        piece = pieces[0]
        volume += piece.Volume
        inertia = piece.MatrixOfInertia
        # Isolate integral((z-centroid_z)^2 dV) and divide by span.
        iz2 = (inertia.A11 + inertia.A22 - inertia.A33) / (2 * h)
        k = MODULUS * iz2 / h**3 * np.array([
            [12, 6*h, -12, 6*h], [6*h, 4*h*h, -6*h, 2*h*h],
            [-12, -6*h, 12, -6*h], [6*h, 2*h*h, -6*h, 4*h*h]])
        m = DENSITY * piece.Volume / 420 * np.array([
            [156, 22*h, 54, -13*h], [22*h, 4*h*h, 13*h, -3*h*h],
            [54, 13*h, 156, -22*h], [-13*h, -3*h*h, -22*h, 4*h*h]])
        block = np.s_[2*i:2*i+4, 2*i:2*i+4]
        stiffness[block] += k
        mass[block] += m
    return nodes, stiffness, mass, volume


def response(shape, step):
    nodes, stiffness, mass, volume = assembly_matrices(shape, step)
    drive = np.zeros(2 * len(nodes))
    drive[::2] = 1  # base acceleration translates every node equally
    load = (mass @ drive)[2:] * G
    k, m = stiffness[2:, 2:], mass[2:, 2:]
    h = 2 * nodes.index(FACE) - 2
    static = solve(k, load, assume_a="pos")
    values, vecs = eigh(k, m, subset_by_index=[0, 1], driver="gvx")
    freq = np.sqrt(values[0]) / (2 * np.pi)
    mode = vecs[:, 0]  # mass-normalized
    first_static = abs(mode[h] * (mode.T @ load) / values[0])
    print(f"Maximum element {step:g} mm, {len(nodes)-1} elements, finger volume {volume:.4f} mm³")
    print(f"  first bending mode {freq:.2f} Hz; next {np.sqrt(values[1])/(2*np.pi):.2f} Hz")
    print(f"  tooth displacement per g at low frequency {static[h]:.7f} mm/g")
    print(f"  first-mode contribution to static response {first_static:.7f} mm/g")
    for damping in (0.02, 0.05):
        print(f"  first-mode steady sinusoid at natural frequency, damping ratio {damping:g}: "
              f"{first_static/(2*damping):.5f} mm/g (linear, pre-contact)")
    print(f"  illustrative closure loss relative to worst nominal vertical freeplay: "
          f"{100*static[h]/.71:.3f}% of 0.71 mm per g at low frequency")


def restraint(slider, guide):
    axis = App.Vector(1, 0, 0)
    pivot = App.Vector(0, 0, 13.75)
    posed = slider.copy()
    posed.rotate(pivot, axis, -2.5)
    posed.translate(App.Vector(0, 0, 0.0541120434))
    print(f"Previous unfavorable -2.5 degree pitch pose intersects revised positive guide by "
          f"{posed.common(guide).Volume:.5f} mm³.")
    for downward in (0.249, 0.251):
        posed = slider.copy()
        posed.translate(App.Vector(0, 0, -downward))
        print(f"Pure drop {downward:g} mm: guide intersection {posed.common(guide).Volume:.6f} mm³.")
    print("Nominal shoulder top 17.03, fixed edge 16.07, shelf gap 0.25 mm;")
    print("parallel, lower-shelf-supported slider has 0.71 mm tooth/shoulder overlap.")


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    slider = Part.read(str(folder / "slider_relaxed.step"))
    guide = Part.read(str(folder / "guide_positive.step"))
    print("Base acceleration is local to the fixed finger root and normal to the leaf.")
    print("Normalized E=1000 MPa, density=1 g/cm³. No material, damping or input measured.")
    restraint(slider, guide)
    for step in (0.5, 0.25):
        response(slider, step)
