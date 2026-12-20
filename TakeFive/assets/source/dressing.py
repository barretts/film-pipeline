"""Small furnishings, tabletop details and wall decorations."""

from math import cos, sin
from registry import category
from stationery import landscape
from keepsakes import watch_face

decor = category("Set dressing")


@decor("Service bell", "hotel reception desk brass ring lobby", 21, 15)
def bell(m):
    m.lathe("graphite", [(0, 4.17), (0.16, 4.48), (0.67, 4.49), (1.02, 4.12), (1.34, 3.46)])
    m.disk("brass", (0, 0, 1.69), 0.69, 1.09)
    m.lathe(
        "brass",
        [
            (1.55, 4.024),
            (1.69, 4.16),
            (1.88, 4.04),
            (2.41, 3.96),
            (3.18, 3.7),
            (3.96, 3.21),
            (4.62, 2.55),
            (5.13, 1.69),
            (5.39, 0.77),
            (5.41, 0.31),
        ],
        56,
    )
    m.disk("steel", (0, 0, 5.82), 0.266, 1.03)
    m.disk("graphite", (0, 0, 6.52), 1.09, 0.49)
    m.anchor("button", (0, 0, 6.765))


@decor("Bedside lamp", "shade lamp ceramic table light bedroom", 12, 26)
def lamp(m):
    m.disk("brass", (0, 0, 1.21), 8.96, 2.42, n=56)
    m.lathe(
        "teal",
        [
            (2.16, 6.68),
            (3.27, 7.21),
            (5.83, 8.21),
            (9.21, 8.06),
            (12.33, 6.9),
            (16.41, 4.01),
            (18.66, 3.18),
            (20.58, 3.22),
            (21.48, 3.68),
        ],
        56,
    )
    m.disk("brass", (0, 0, 22.1), 3.73, 1.37)
    m.disk("bronze", (0, 0, 28.69), 1.39, 12.46)
    m.ball("porcelain", (0, 0, 36.75), (3.69, 3.69, 5.13))
    m.lathe("flax", [(26.45, 17.54), (47.18, 11.7), (47.18, 11.55), (26.45, 17.39)], 64, loop=True)
    for z, r in ((26.45, 17.46), (47.18, 11.64)):
        m.hoop("brass", (0, 0, z), r, 0.287, segments=64)
    for i in range(3):
        with m.at(rotate=(0, 0, 120 * i)):
            m.rod("brass", (0, 0, 29.13), (17.46, 0, 26.45), 0.156)
    m.anchor("light", (0, 0, 36.75))


@decor("Twin bell alarm", "clock bedside time morning alarm", 15, 24)
def alarm_clock(m):
    for side in (-1, 1):
        m.rod("brass", (side * 3.66, 0, 3.81), (side * 5.38, 0, 0.48), 0.48)
        m.box("graphite", (side * 5.38, 0, 0.37), (1.38, 2.63, 0.74), 0.34)
        with m.at((side * 4.99, 0, 15.88), (0, side * 31, 0)):
            m.disk("iron", (0, 0, 0), 0.317, 3.39)
            m.lathe(
                "coral", [(1, 3.647), (1.3, 3.701), (2.41, 3.22), (3.34, 2.21), (3.81, 1.24), (3.952, 0.37)]
            )
            m.disk("brass", (0, 0, 4.07), 0.64, 0.47)
    m.disk("coral", (0, 0, 9.61), 8.55, 4.96, (90, 0, 0), n=56)
    with m.at((0, -1.86, 9.61), (90, 0, 0)):
        watch_face(m, 7.719, True)
    m.disk("steel", (0, 0, 18.98), 0.13, 2.81)
    m.disk("brass", (0, 0, 20.27), 0.78, 1.17)
    m.anchor("face", (0, -3.53, 9.61))


def frame(m, w, h):
    m.box("walnut", (0, 0, 0), (w, h, 1.89), 0.38)
    m.box("brass", (0, 0, 0.92), (w * 0.94, h * 0.92, 0.18), 0.085)
    m.box("paper", (0, 0, 1.011), (w * 0.92, h * 0.89, 0.14))
    with m.at((0, 0, 1.082)):
        landscape(m, w * 0.799, h * 0.748)
    m.anchor("image", (0, 0, 1.241))


@decor("Framed photograph", "picture portrait keepsake tabletop landscape", 17, 24)
def photo_frame(m):
    m.box("walnut", (0, 0, 0.656), (18.01, 7.97, 1.31), 0.54)
    with m.at((0, -0.55, 9.28), (80, 0, 0)):
        frame(m, 21, 17.16)
    m.anchor("grip", (9.93, 0, 10.33))


@decor("Mountain print", "framed painting art picture wall landscape", 8, 18)
def wall_art(m):
    with m.at((0, 0, 23), (90, 0, 0)):
        frame(m, 69, 46)
    m.anchor("wall", (0, 0.945, 23))


@decor("Wall clock", "time analog round office wall", 9, 25)
def wall_clock(m):
    with m.at((0, 0, 15.53), (90, 0, 0)):
        m.disk("walnut", (0, 0, 0), 15.53, 4.6, n=56)
        with m.at((0, 0, 1.13), scale=(1, 1, 0.63)):
            watch_face(m, 14.38, True)
    m.anchor("wall", (0, 2.3, 15.53))
    m.anchor("face", (0, -3.09, 15.53))


@decor("Pillar candle", "wax candle wick brass holder", 25, 23)
def candle(m):
    m.lathe(
        "brass", [(0, 3.29), (0.22, 3.88), (0.61, 4.57), (1.42, 5.28), (1.48, 5.09), (0.99, 4.31), (0.63, 3.57)]
    )
    m.lathe(
        "cream",
        [
            (0.611, 3.381),
            (10.28, 3.381),
            (10.51, 3.19),
            (10.57, 2.81),
            (10.47, 2.56),
            (9.94, 2.01),
            (9.88, 1.51),
        ],
    )
    m.rod("black", (0, 0, 9.84), (0.19, 0, 11.04), 0.113)
    m.anchor("wick", (0.19, 0, 11.04))


@decor("Room service tray", "hotel serving tray restaurant drinks", 36, -24)
def tray(m):
    m.slab("walnut", (0, 0, 0.82), (46.21, 32.25, 1.64), 1.81)
    m.slab("oak", (0, 0, 1.649), (44.54, 30.36, 0.2), 1.04)
    for s in (-1, 1):
        m.box("walnut", (0, s * 15.489, 2.28), (44.55, 1.15, 2.41), 0.514)
        m.box("walnut", (s * 22.43, 0, 2.38), (1.17, 30.65, 3.02), 0.521)
        m.tube(
            "brass",
            [
                (s * 22.44, -5.83, 3.44),
                (s * 22.44, -5.83, 6.72),
                (s * 22.44, -4.93, 7.37),
                (s * 22.44, 4.93, 7.37),
                (s * 22.44, 5.83, 6.72),
                (s * 22.44, 5.83, 3.44),
            ],
            0.51,
        )
        m.anchor("left" if s < 0 else "right", (s * 22.44, 0, 7.37))
    m.surface("inside", (0, 0, 1.749), 42.84, 29.16)


@decor("Hardback books", "stack library novels reading bookshelf", 29, 28)
def books(m):
    z = 0
    for color, w, d, h, angle in [
        ("oxblood", 18, 24, 3.7, 7),
        ("forest", 18.8, 24.9, 3.02, -4),
        ("ochre", 16.6, 23.7, 2.61, 3),
    ]:
        with m.at((0, 0, z), (0, 0, angle)):
            for level in (0.17, h - 0.17):
                m.box(color, (0, 0, level), (w, d, 0.34), 0.16)
            m.box("vellum", (0, 0.06, h / 2), (w - 0.54, d - 0.68, h - 0.67), 0.15)
            m.box(color, (-w / 2 + 0.52, 0, h / 2), (1.08, d, h), 0.51)
            for y in (-0.382 * d, 0.382 * d):
                m.box("brass", (-w / 2 - 0.02, y, h / 2), (0.117, 0.34, h - 0.59), 0.05)
        z += h
    m.surface("cover", (0, 0, z), 14.21, 21.61)


@decor("Tissue box", "clinic hotel paper tissues tear", 24, 29)
def tissues(m):
    m.box("teal", (0, 0, 4.29), (21.33, 12.41, 8.58), 0.6)
    m.box("cream", (0, 0, 7.16), (21.37, 12.46, 0.45), 0.156)
    m.slab("ink", (0, 0, 8.55), (13.43, 4.01, 0.22), 1.99)
    with m.at((0, 0, 8.49), (90, 0, 0)):
        m.prism(
            "paper",
            [
                (-4.54, 0),
                (4.32, 0),
                (5.74, 3.51),
                (4.11, 6.49),
                (1.57, 5.33),
                (-2.38, 7.41),
                (-6.15, 5.62),
                (-4.92, 2.93),
            ],
            0,
            0.17,
        )
        m.prism("flax", [(-4.14, 0), (1.69, 0), (0.93, 1.88), (1.57, 5.33), (-2.21, 2.27)], 0.12, 0.18)
    m.anchor("grip", (-1.09, 0, 13.74))


def leaf(m, base, rot, size, color):
    with m.at(base, rot):
        with m.at((0, 0, size * 0.5)):
            m.ball(color, (0, 0, 0), (size * 0.211, size * 0.054, size), n=16)
            m.rod("moss", (0, -size * 0.022, -size * 0.87), (0, -size * 0.05, size * 0.69), size * 0.017, n=8)


@decor("Potted leaves", "plant terracotta office greenery", 24, 27)
def houseplant(m):
    m.lathe("brick", [(0, 6.89), (15.12, 9.71), (15.12, 8.69), (1.14, 5.84)])
    m.lathe("brick", [(12.91, 10.28), (16.12, 10.38), (16.12, 8.91), (12.91, 8.91)], loop=True)
    m.disk("espresso", (0, 0, 14.09), 8.95, 1.54)
    for i in range(16):
        with m.at(rotate=(0, 0, i * 137.51)):
            ring = i // 5
            angle = 60 - ring * 17 + sin(i) * 6
            leaf(
                m,
                (0, 5 - ring * 1.3, 16.69 + ring * 1.52),
                (-angle, 0, 7),
                11 + 1.21 * ring + cos(i),
                ("leaf", "jade", "moss", "leaf")[i % 4],
            )


@decor("Bouquet", "flowers vase gift floral wedding", 17, 16)
def flowers(m):
    m.lathe(
        "porcelain",
        [
            (0, 5.36),
            (0.42, 5.87),
            (8.21, 7.62),
            (13.29, 7.02),
            (17.29, 4.14),
            (21.31, 3.97),
            (22.96, 4.71),
            (22.96, 4.21),
            (21.34, 3.52),
            (15, 3.29),
        ],
    )
    m.hoop("brass", (0, 0, 22.8), 4.57, 0.236)
    for i in range(9):
        with m.at(rotate=(0, 0, i * 137.51)):
            r = 4.2 if i < 3 else 11.13
            h = (42.63 if i < 3 else 35.34) + 1.84 * cos(i)
            m.tube("leaf", [(0, 0, 14.96), (0, 1.79, 22.95), (0, r, h)], 0.217, 8)
            m.rod("leaf", (0, 1.79, 22.95), (0, 3.34, 25.61), 0.193, 8)
            leaf(m, (0, 3.34, 25.61), (-54, 0, -21), 6.41, "leaf" if i % 2 else "moss")
            with m.at((0, r, h), (-42 if i >= 3 else -19, 0, 0)):
                m.ball("ochre", (0, 0, 0.57), (1.21, 1.21, 0.86), n=14)
                for j in range(8):
                    with m.at(rotate=(0, 0, j * 45)):
                        m.ball(
                            ("coral", "cream", "pink")[i % 3],
                            (0, 2.12, 0.34),
                            (1.08, 2.13, 0.54),
                            (15, 0, 0),
                            n=12,
                        )
