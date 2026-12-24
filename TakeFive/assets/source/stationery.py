"""Paper inserts, letters, signature props and office supplies."""

from math import pi, sin, cos, tau
from registry import category

paper = category("Paper and desk")


def envelope_body(m, color):
    m.slab(color, (0, 0, 0.153), (16.2, 11.4, 0.306), 0.095)
    # Overlapping folds, each a separately selectable island.
    for sign in (-1, 1):
        x = 8.08 * sign
        m.prism(color, [(x, -5.66 * sign), (x, 5.66 * sign), (0.04 * sign, 0)], 0.325, 0.038)
    m.prism(color, [(-8.07, -5.66), (8.07, -5.66), (1.02, 0.35), (-1.02, 0.35)], 0.365, 0.043)
    m.anchor("grip", (-6, 0, 0.19))
    m.anchor("base", (0, 0, 0))


@paper("Sealed invitation", "letter envelope wax wedding blue", 58, 12)
def invitation(m):
    envelope_body(m, "blue")
    m.prism("blue", [(-8.04, 5.67), (-0.35, -0.84), (0.35, -0.84), (8.04, 5.67)], 0.42, 0.055)
    m.disk("gold", (0, -0.58, 0.54), 1.34, 0.2)
    m.hoop("brass", (0, -0.58, 0.68), 1.25, 0.1)
    with m.at((0, -0.58, 0.64)):
        pts = []
        for i in range(16):
            r = 0.96 if i % 2 == 0 else 0.33
            pts.append((r * cos(tau * i / 16), r * sin(tau * i / 16)))
        m.prism("brass", pts, 0.04, 0.075)


@paper("Opened invitation", "letter envelope note wedding blue", 59, 12)
def open_invitation(m):
    envelope_body(m, "blue")
    m.prism("blue", [(-8.02, 5.66), (8.02, 5.66), (0.3, 11.81), (-0.3, 11.81)], 0.286, 0.07)
    with m.at((0, 4.65, 0.51), (0, 0, -4)):
        m.slab("paper", (0, 0, 0), (14.95, 9.13, 0.18), 0.16)
        for y in (-4.09, 4.09):
            m.box("brass", (0, y, 0.102), (14, 0.057, 0.018))
        for x in (-6.98, 6.98):
            m.box("brass", (x, 0, 0.102), (0.057, 8.18, 0.018))
        m.anchor("letter", (0, 0, 0.09))


@paper("Confidential letter", "cream envelope wax seal mail", 57, -13)
def letter(m):
    envelope_body(m, "paper")
    m.prism("vellum", [(-8.08, 5.68), (-0.24, -0.61), (0.24, -0.61), (8.08, 5.68)], 0.43, 0.06)
    m.disk("wax", (0, -0.5, 0.56), 1.44, 0.23)
    m.hoop("wax", (0, -0.5, 0.69), 1.27, 0.132)
    m.hoop("bronze", (0, -0.5, 0.69), 0.73, 0.053)


@paper("Rail ticket", "travel paper voucher stub train", 62, 21)
def ticket(m):
    m.slab("amber", (0, 0, 0.047), (14.8, 6.5, 0.094), 0.32)
    for y in (-2.74, 2.74):
        m.box("ink", (0, y, 0.101), (14, 0.12, 0.012))
    for i in range(17):
        m.box("cream", (4.26, (i - 8) * 0.295, 0.104), (0.069, 0.161, 0.02))
    for x in (-5.68, 5.77):
        m.disk("cream", (x, 0, 0.132), 1.35, 0.043)
        points = []
        for i in range(10):
            r = 0.98 if i % 2 == 0 else 0.43
            points.append((x - r * sin(pi * i / 5), r * cos(pi * i / 5)))
        m.prism("ink", points, 0.17, 0.04)
    for y, w in [(1.03, 6.34), (0.36, 4.93), (-0.71, 5.51), (-1.37, 3.3)]:
        m.box("ink", (-3.14 + w / 2, y, 0.13), (w, 0.22, 0.045))
    m.anchor("grip", (-5.9, 0, 0.08))


def landscape(m, width, height):
    # Original miniature landscape for photographs and frames.
    def xy(points):
        return [(width * x, height * y) for x, y in points]

    m.box("sky", (0, 0, 0.015), (width, height, 0.03))
    m.disk("cream", (width * 0.22, height * 0.213, 0.039), min(width, height) * 0.14, 0.026)
    m.prism(
        "velvet",
        xy([(-0.5, -0.46), (0.5, -0.46), (0.5, 0.1), (0.27, -0.05), (-0.15, 0.31), (-0.5, 0.04)]),
        0.065,
        0.024,
    )
    m.prism(
        "forest",
        xy([(-0.5, -0.46), (0.5, -0.46), (0.5, 0.03), (0.28, 0.145), (-0.24, -0.09), (-0.5, 0.12)]),
        0.09,
        0.024,
    )
    m.box("teal", (0, -height * 0.346, 0.115), (width, height * 0.308, 0.026))
    for j, (x, w) in enumerate(((0.22, 0.19), (0.19, 0.09), (0.24, 0.14))):
        m.box("cream", (x * width, -height * (0.252 + 0.061 * j), 0.143), (width * w, height * 0.021, 0.017))


@paper("Instant photograph", "print postcard picture landscape evidence", 65, 14)
def photograph(m):
    m.slab("paper", (0, 0, 0.061), (8.9, 10.7, 0.122), 0.08)
    with m.at((0, 0.66, 0.122)):
        landscape(m, 7.99, 7.99)
    m.anchor("grip", (0, -4.6, 0.05))


@paper("Case folder", "documents file evidence tab manila", 50, -20)
def folder(m):
    m.slab("kraft", (0, 0, 0.12), (32, 24, 0.24), 0.32)
    m.slab("kraft", (-9, 12.45, 0.12), (12, 2.8, 0.24), 0.48)
    for i in range(4):
        m.box("paper", (0, 0.2, 0.34 + i * 0.21), (30.1, 22.9, 0.205), 0.06, rotate=(0, 0, i * 0.75 - 0.74))
    m.slab("vellum", (0, -0.74, 1.16), (32, 22.8, 0.16), 0.32)
    m.box("kraft", (0, -11.75, 0.66), (31.76, 0.69, 1.23), 0.28)
    for x in (-14.5, 14.5):
        m.box("leather", (x, -0.74, 1.269), (0.058, 21.83, 0.04))
    m.slab("paper", (-8.51, 5.06, 1.29), (10, 4, 0.069), 0.21)
    m.slab("wax", (13.74, 0.33, 1.31), (2.3, 22.35, 0.16), 0.09)
    m.anchor("grip", (-14.1, 0, 0.7))


def notebook(m, cover, pages):
    m.slab(cover, (0, 0, 0.17), (14, 20.6, 0.34), 0.54)
    m.slab(cover, (0, 0, 2.27), (14, 20.6, 0.34), 0.54)
    m.slab("paper", (0, 0, 1.22), (13.42, 20, 1.85), 0.37)
    for i in range(5):
        m.slab("vellum", (0, 0, 0.57 + i * 0.34), (13.44, 20.02, 0.048), 0.38)
    m.box(cover, (-6.78, 0, 1.23), (0.77, 20.36, 2.43), 0.32)
    if pages:
        m.box("wax", (3, -8.3, 0.78), (0.75, 6.83, 0.18))


@paper("Pocket journal", "book diary notebook leather closed", 42, 31)
def journal(m):
    notebook(m, "oxblood", True)
    m.box("brass", (0, 4.53, 2.49), (5.6, 3.2, 0.085), 0.036)
    m.box("oxblood", (0, 4.53, 2.55), (5.27, 2.88, 0.085), 0.036)
    m.box("ink", (5.45, 0, 1.305), (0.81, 20.7, 2.61), 0.25)
    m.anchor("grip", (-6, 0, 1.24))
    m.anchor("base", (-6.78, 0, 0))


@paper("Open journal", "book diary paper notebook reading", 54, 17)
def open_journal(m):
    m.slab("oxblood", (0, 0, 0.18), (28.29, 20.67, 0.36), 0.41)
    for s in (-1, 1):
        m.slab("paper", (6.92 * s, 0, 0.88), (13.56, 20.1, 1.07), 0.33)
        with m.at((6.98 * s, 0, 1.46), (0, 1.57 * s, 0)):
            m.slab("flax", (0, 0, 0), (13.63, 20.11, 0.21), 0.28)
            for i in range(16):
                m.box("linen", (0, 7.9 - i * 1.08, 0.124), (11, 0.032, 0.02))
    m.box("wax", (0.012, -0.95, 1.775), (0.54, 21.27, 0.07))
    m.anchor("grip", (12, 0, 1.23))
    m.anchor("base", (0, 0, 0))


@paper("Fountain pen", "writing signature black gold nib", 48, -55)
def pen(m):
    with m.at((0, 0, 0.63), (90, 0, 0)):
        m.lathe("ink", [(-7, 0.29), (-6.43, 0.51), (-1.6, 0.58), (3.25, 0.59), (3.44, 0.49), (4.79, 0.39)])
        for z, r, h in [
            (-6.95, 0.37, 0.19),
            (-2.21, 0.61, 0.13),
            (-1.95, 0.61, 0.14),
            (3.28, 0.61, 0.27),
            (4.85, 0.43, 0.21),
        ]:
            m.disk("brass", (0, 0, z), r, h)
        m.box("gold", (0, 0.583, -4.98), (0.185, 0.092, 3.75), 0.042)
        with m.at((0, 0.138, 4.92), (90, 0, 0)):
            m.prism("gold", [(-0.34, 0), (0.34, 0), (0.35, 1), (0, 2.29), (-0.35, 1)], 0, 0.124)
            m.box("ink", (0, 1.39, -0.072), (0.039, 1.26, 0.025))
    m.anchor("grip", (0, -2.94, 0.62))


@paper("Office clipboard", "clinic report file chart signature", 49, -21)
def clipboard(m):
    m.slab("suede", (0, 0, 0.28), (23, 32.5, 0.56), 0.84)
    m.box("paper", (0, -0.22, 0.78), (21, 29.7, 0.45), 0.11)
    m.slab("steel", (0, 14.69, 1.14), (9, 2.7, 0.56), 0.54)
    m.rod("chrome", (-4, 14.8, 1.55), (4, 14.8, 1.55), 0.39)
    m.box("graphite", (0, 13.31, 1.14), (9.33, 0.34, 0.33), 0.15)
    m.anchor("grip", (-10, 0, 0.53))
