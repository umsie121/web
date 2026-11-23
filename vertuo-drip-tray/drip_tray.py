"""Parametric drip tray for the original Nespresso Vertuo (GCA1 / ENV135).
Run: python3 drip_tray.py  -> writes vertuo_drip_tray.3mf and vertuo_fit_test.3mf
All dimensions in mm. Measure your machine and edit the PARAMETERS block.
"""
import numpy as np, trimesh, manifold3d as m3d

# ---------------- PARAMETERS (measure these) ----------------
CUTOUT_W   = 77.0   # width of the U-cutout opening at its narrowest (front mouth)
CLEARANCE  = 1.0    # total side play so the tray slides in/out easily
HEIGHT     = 27.0   # counter -> top surface of the black base plate (tray is flush)
WALL       = 2.0
FLOOR      = 1.6
GRATE_T    = 2.4    # grate thickness
LEDGE      = 2.0    # inner ledge the grate rests on
GRATE_GAP  = 0.4    # radial clearance grate <-> tray wall
HOLE_D     = 3.6    # grate hole size
HOLE_PITCH = 5.6
GRATE_RIM  = 3.0    # solid ring around grate edge
NOTCH_W    = 14.0   # finger notch at the front to lift the grate out
# -------------------------------------------------------------
SEG = 128
R = (CUTOUT_W - CLEARANCE) / 2

def cyl(h, r, z=0):
    return m3d.Manifold.cylinder(h, r, r, SEG).translate([0, 0, z])

def tray():
    body = cyl(HEIGHT, R)
    cavity = cyl(HEIGHT, R - WALL - LEDGE, FLOOR)               # well below ledge
    seat = cyl(GRATE_T + 1, R - WALL, HEIGHT - GRATE_T)          # recess for grate
    notch = m3d.Manifold.cube([NOTCH_W, WALL + 2, GRATE_T + 4]).translate(
        [-NOTCH_W / 2, -R - 1, HEIGHT - GRATE_T - 3])            # finger notch, front (-Y)
    return body - cavity - seat - notch

def grate():
    gr = R - WALL - GRATE_GAP
    disc = cyl(GRATE_T, gr)
    holes = []
    hex_r = HOLE_D / np.sqrt(3)  # hexagon across-flats = HOLE_D
    dy = HOLE_PITCH * np.sqrt(3) / 2
    n = int(gr / HOLE_PITCH) + 2
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            x = i * HOLE_PITCH + (j % 2) * HOLE_PITCH / 2
            y = j * dy
            if np.hypot(x, y) + hex_r < gr - GRATE_RIM:
                holes.append(m3d.Manifold.cylinder(GRATE_T + 2, hex_r, hex_r, 6)
                             .translate([x, y, -1]))
    return disc - m3d.Manifold.batch_boolean(holes, m3d.OpType.Add)

def fit_test():
    h = 6.0
    return cyl(h, R) - cyl(h + 2, R - 1.6, -1)

def to_mesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)

def export(path, parts):
    scene = trimesh.Scene()
    x = 0
    for name, m in parts:
        t = to_mesh(m)
        t.apply_translation([x, 0, 0])
        x += t.extents[0] + 10
        assert t.is_watertight, name
        scene.add_geometry(t, node_name=name, geom_name=name)
    scene.export(path)

if __name__ == "__main__":
    t, g = tray(), grate()
    export("vertuo_drip_tray.3mf", [("drip_tray", t), ("grate", g)])
    export("vertuo_fit_test.3mf", [("fit_test_ring", fit_test())])
    cap = (np.pi * (R - WALL - LEDGE) ** 2 * (HEIGHT - FLOOR - GRATE_T)) / 1000
    print(f"tray Ø{2*R:.1f} x {HEIGHT} mm, grate Ø{2*(R-WALL-GRATE_GAP):.1f} mm, "
          f"capacity ≈ {cap:.0f} ml")
