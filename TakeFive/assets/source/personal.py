"""Luggage, everyday carry and small vanity or medicine cabinet props."""

from math import cos, sin, pi
from registry import category

personal = category("Personal effects")


def strap(m, width, height, wire, mat):
    m.tube(mat, [(width * cos(pi * i / 28) / 2, 0, height * sin(pi * i / 28)) for i in range(29)], wire, 12)


def latch(m, x, y, z):
    m.box("brass", (x, y, z), (3.18, 0.68, 4.61), 0.28)
    m.box("bronze", (x, y - 0.345, z + 0.78), (2.42, 0.28, 1.36), 0.133)
    m.box("gold", (x, y - 0.55, z + 1.01), (2.16, 0.31, 1.51), 0.12)
    m.disk("ink", (x, y - 0.37, z - 0.96), 0.36, 0.218, (90, 0, 0))


@personal("Leather briefcase", "suitcase case bag work money documents", 18, 28)
def briefcase(m):
    m.box("walnut", (0, 0, 15.95), (43.51, 11.02, 31.33), 1.51, 6)
    for y in (-3.08, 3.08):
        m.box("leather", (0, y, 15.95), (44, 5.56, 31.86), 1.53, 6)
    for x in (-13.08, 13.08):
        m.box("suede", (x, -5.87, 15.92), (3.27, 0.24, 30.64), 0.119)
        m.box("suede", (x, 0, 31.88), (3.27, 10.83, 0.24), 0.119)
        latch(m, x, -6.01, 26.04)
        for y in (-3.4, 3.4):
            m.disk("brass", (x, y, 0.24), 0.841, 0.48)
    for x in (-6.69, 6.69):
        m.box("brass", (x, 0, 32.26), (2.96, 3.12, 0.83), 0.4)
    m.tube(
        "leather",
        [
            (-6.69, 0, 32.36),
            (-6.63, 0, 35.47),
            (-6.11, 0, 36.42),
            (-5.21, 0, 36.91),
            (5.21, 0, 36.91),
            (6.11, 0, 36.42),
            (6.63, 0, 35.47),
            (6.69, 0, 32.36),
        ],
        1.14,
        14,
    )
    m.anchor("grip", (0, 0, 36.91))


@personal("Carry on case", "rolling suitcase luggage hotel travel wheels", 15, 29)
def suitcase(m):
    for sign in (-1, 1):
        for y in (-7.49, 7.49):
            x = 14 * sign
            m.disk("rubber", (x, y, 2.67), 2.67, 3.85, (0, 90, 0))
            m.disk("iron", (x, y, 2.67), 1.81, 4, (0, 90, 0))
            m.box("iron", (x, y, 5.84), (3.4, 4.14, 4.22), 0.76)
        m.box("forest", (0, 5.48 * sign, 29.64), (35.42, 10.97, 48.16), 3.6, 7)
        for x in (-11.4, -5.7, 0, 5.7, 11.4):
            m.box("teal", (x, sign * 10.87, 29.64), (1.38, 1.02, 37.73), 0.49)
        m.rod("steel", (sign * 7.36, 6, 52), (sign * 7.36, 6, 84.63), 0.987)
        m.rod("chrome", (sign * 7.36, 6, 84.63), (sign * 7.36, 6, 99.09), 0.749)
        m.box("iron", (sign * 7.36, 6, 54.3), (3.62, 3.91, 1.73), 0.6)
    m.box("rubber", (0, 0, 29.64), (35.57, 2.04, 48.26), 0.94)
    m.box("graphite", (0, 6, 99.51), (17.68, 3.29, 3.04), 1.25)
    m.box("teal", (0, 6, 100.98), (6.2, 1.89, 0.34), 0.165)
    m.box("leather", (17.88, -1.15, 46.18), (0.53, 5.73, 8.68), 0.25, rotate=(8, 0, 0))
    m.box("paper", (18.22, -1.12, 45.89), (0.2, 4.58, 6.49), 0.09, rotate=(8, 0, 0))
    m.anchor("grip", (0, 6, 99.51))


@personal("Top handle handbag", "purse bag leather fashion", 20, 29)
def handbag(m):
    m.box("plum", (0, 0, 10.39), (29.7, 11.48, 20.78), 2.61, 6)
    m.box("oxblood", (0, -1.14, 16.18), (30.02, 10.93, 10), 2.13, 6)
    m.box("leather", (0, -6.62, 13.02), (4.13, 0.328, 7.83), 0.149)
    latch(m, 0, -6.92, 12.77)
    for side in (-1, 1):
        m.hoop("brass", (side * 6.92, 0.27, 21.42), 1.41, 0.27, (90, 0, 0))
        m.box("saddle", (side * 6.92, 0.27, 20.82), (2.07, 1.44, 1.82), 0.67)
    with m.at((0, 0.27, 22.72)):
        strap(m, 13.85, 10.1, 0.81, "oxblood")
    m.anchor("grip", (0, 0.27, 32.82))


@personal("Boutique bag", "shopping paper gift bag", 23, 27)
def shopping_bag(m):
    m.box("kraft", (0, 0, 0.11), (26, 12, 0.22))
    for side in (-1, 1):
        m.box("kraft", (side * 12.88, 0, 15.5), (0.24, 11.88, 31))
        m.box("vellum", (0, side * 5.9, 15.5), (26, 0.23, 31))
        m.box("oxblood", (0, side * 6.02, 2.12), (26, 0.07, 1.24))
        for x in (-6.27, 6.27):
            m.hoop("brass", (x, side * 6.02, 28), 0.51, 0.15, (90, 0, 0))
        with m.at((0, side * 5.97, 28), (side * 6, 0, 0)):
            strap(m, 12.54, 12, 0.31, "oxblood")
    with m.at((0, -6.01, 16), (90, 0, 0)):
        m.hoop("oxblood", (0, 0, 0), 4.01, 0.158)
        m.prism("oxblood", [(-2.37, -1.56), (2.37, -1.56), (0, 2.41)], 0.079, 0.129)
    m.surface("inside", (0, 0, 0.22), 24.94, 10.42, 30.78)
    m.anchor("grip", (0, -4.72, 39.91))


@personal("Overnight bag", "duffel travel gym luggage carry", 21, 32)
def duffel(m):
    m.box("suede", (0, 0, 3.6), (49.98, 24.03, 7.2), 3.57, 7)
    m.box("sage", (0, 0, 13.64), (50.38, 24.31, 24.73), 7.94, 8)
    m.rod("suede", (-19.61, 0, 25.9), (19.61, 0, 25.9), 0.51)
    for s in (-1, 1):
        for x in (-11.96, 11.96):
            m.box("leather", (x, s * 11.85, 12.72), (3.42, 1.09, 16.46), 0.54)
            m.disk("brass", (x, s * 12.42, 19.01), 0.59, 0.22, (90, 0, 0))
        with m.at((0, s * 11.97, 20), (s * 23, 0, 0)):
            strap(m, 23.92, 18.8, 1.18, "leather")
        m.box("saddle", (s * 24.59, 0, 12.86), (2.13, 12.33, 10.84), 1.061)
        m.box("leather", (s * 24.89, 0, 17.88), (2.42, 12.77, 4.01), 1.17)
    m.hoop("gold", (19.79, 0, 26.27), 1, 0.15)
    m.anchor("grip", (0, -4.61, 37.31))


@personal("Billfold", "wallet leather money cards purse", 36, 21)
def wallet(m):
    m.box("suede", (0, 0, 0.81), (11.89, 9.42, 1.62), 0.66)
    m.slab("ink", (0.35, -0.126, 0.68), (11.87, 8.4, 0.31), 0.39)
    for z in (0.16, 1.63):
        m.slab("leather", (0, 0, z), (12.21, 9.56, 0.32), 0.65)
    m.rod("leather", (-5.47, -4.21, 0.88), (-5.47, 4.21, 0.88), 0.89)
    for s in (-1, 1):
        m.rod("saddle", (-5.12, s * 4.45, 1.799), (5.61, s * 4.45, 1.799), 0.028)
    m.rod("saddle", (5.61, -4.45, 1.799), (5.61, 4.45, 1.799), 0.028)
    m.slab("brass", (4.01, -3.21, 1.82), (2.01, 1.04, 0.12), 0.19)
    m.anchor("grip", (-4.54, 0, 0.91))


@personal("Reading glasses", "eyeglasses spectacles eyewear frames", 21, 21)
def glasses(m):
    for s in (-1, 1):
        with m.at((s * 3.36, 0, 2.364), (87, 0, 0), scale=(1.17, 1, 1)):
            m.hoop("oxblood", (0, 0, 0), 2.18, 0.183, segments=56)
            m.disk("glass", (0, 0, 0), 2.07, 0.147, n=56)
        x = s * 6.27
        m.box("brass", (s * 6.03, 0, 3.09), (0.87, 0.45, 0.43), 0.18)
        m.tube(
            "oxblood",
            [
                (x, 0, 3.09),
                (s * 6.49, 0.44, 3.09),
                (s * 6.58, 8.59, 3.03),
                (s * 6.54, 10.47, 2.86),
                (x, 11.51, 2.42),
                (s * 5.88, 13.69, 0.137),
            ],
            0.185,
        )
    m.tube("brass", [(-0.86, 0, 2.79), (-0.52, 0, 3.24), (0, 0, 3.37), (0.52, 0, 3.24), (0.86, 0, 2.79)], 0.171)
    m.anchor("bridge", (0, 0, 3.2))
    m.anchor("grip", (6.47, 0.62, 3.09))


@personal("Lipstick", "makeup cosmetic vanity red", 18, 26)
def lipstick(m):
    m.lathe("plum", [(0, 0.94), (0.16, 1.04), (4.31, 1.04), (4.41, 0.89)])
    m.disk("gold", (0, 0, 4.28), 1.05, 0.31)
    m.disk("brass", (0, 0, 5.43), 0.824, 2.16)
    m.disk("gold", (0, 0, 6.39), 0.871, 0.35)
    m.disk("wax", (0, 0, 7.19), 0.658, 1.88)
    m.ball("wax", (0, 0, 8.02), (0.653, 0.655, 0.86), (0, 21, 0))
    m.anchor("grip", (0, 0, 2.52))


@personal("Perfume bottle", "scent vanity cosmetics atomizer", 23, 25)
def perfume(m):
    m.box("glass", (0, 0, 3.68), (7.79, 4.07, 7.36), 0.89, 6)
    m.box("pink", (0, 0, 3.57), (6.94, 3.29, 5.61), 0.74, 6)
    m.disk("gold", (0, 0, 7.83), 1.59, 1.07)
    m.disk("brass", (0, 0, 8.84), 1.26, 1.07)
    m.disk("ink", (0, -1.26, 8.8), 0.185, 0.049, (90, 0, 0))
    m.box("cream", (0, -2.04, 3.77), (4.39, 0.068, 3.88), 0.034)
    m.hoop("gold", (0, -2.12, 3.77), 1.16, 0.079, (90, 0, 0))
    m.anchor("grip", (0, 0, 3.93))


@personal("Prescription bottle", "clinic medicine pills pharmacy hospital", 24, 27)
def prescription(m):
    m.lathe("amber", [(0, 1.81), (0.24, 2.021), (6.89, 2.021), (7.24, 1.81), (8.11, 1.81)])
    m.disk("paper", (0, 0, 3.94), 2.046, 4.84, n=48)
    m.disk("teal", (0, 0, 5.61), 2.061, 0.66, n=48)
    m.disk("porcelain", (0, 0, 8.09), 2.32, 1.43, n=48)
    for i in range(36):
        with m.at(rotate=(0, 0, i * 10)):
            m.box("porcelain", (0, 2.31, 8.11), (0.16, 0.21, 1.12), 0.064)
    for z, angle, height in ((3.54, 0.531, 0.58), (2.87, 0.149, 0.76), (4.21, 0.149, 0.76)):
        arc = [(2.063 * sin(angle * i / 10), -2.063 * cos(angle * i / 10)) for i in range(-10, 11)]
        m.prism("teal", arc + [(arc[-1][0], -1.69), (arc[0][0], -1.69)], z, height)
    m.anchor("grip", (0, 0, 3.58))
    m.anchor("cap", (0, 0, 8.1))


@personal("Gift box", "parcel wrapped present ribbon anniversary", 33, 26)
def gift(m):
    m.box("velvet", (0, 0, 5.98), (22.61, 17.72, 11.96), 0.45)
    m.box("teal", (0, 0, 11.62), (23.25, 18.32, 2.52), 0.347)
    m.box("brass", (0, 0, 6.48), (23.37, 2.77, 12.96), 0.235)
    m.box("brass", (0, 0, 6.52), (2.79, 18.41, 13.04), 0.23)
    for s in (-1, 1):
        with m.at((s * 3.05, 0, 14.79), (0, -s * 19, 0), scale=(2.2, 1, 1)):
            with m.at(rotate=(90, 0, 0)):
                m.lathe("gold", [(-1.22, 1.52), (1.22, 1.52), (1.22, 1.4), (-1.22, 1.4)], 40, loop=True)
    m.box("brass", (0, 0, 14.06), (2.33, 3.01, 2.25), 1.02)
    m.anchor("grip", (0, -8.87, 5.13))


@personal("Folding umbrella", "rain travel weather umbrella hook", 16, 31)
def umbrella(m):
    m.lathe("blue", [(2.51, 0.57), (8.63, 2.68), (21.66, 3.54), (23.03, 1.09)], 12, smooth=False)
    m.disk("iron", (0, 0, 1.41), 0.64, 2.82)
    m.disk("leather", (0, 0, 17.19), 3.36, 2.67)
    m.disk("brass", (0, -3.39, 17.18), 0.48, 0.21, (90, 0, 0))
    m.disk("steel", (0, 0, 23.62), 0.75, 3.34)
    m.tube(
        "walnut",
        [(0, 0, 24.62), (0, 0, 29.57)]
        + [(3.67 * (1 - cos(pi * i / 24)), 0, 29.57 + 3.67 * sin(pi * i / 24)) for i in range(1, 25)]
        + [(7.34, 0, 28.36)],
        1.08,
        16,
    )
    m.disk("brass", (0, 0, 25.02), 1.13, 0.53)
    m.anchor("grip", (0, 0, 27.51))


@personal("Teddy bear", "toy child gift nursery plush bear", 15, 24)
def teddy(m):
    for s in (-1, 1):
        m.ball("saddle", (s * 6.72, 0, 25.56), (3.29, 1.92, 3.18))
        m.ball("vellum", (s * 6.72, -1.34, 25.56), (2.14, 0.79, 2.18))
        m.ball("saddle", (s * 5.12, -5.82, 4.76), (4.13, 5.53, 4.76), n=28)
        m.ball("vellum", (s * 5.12, -10.59, 4.83), (2.84, 1.14, 3.01))
        m.ball("saddle", (s * 7.18, -1.024, 10.29), (3.14, 3.56, 6.73), (12, -s * 17, 0))
        m.ball("black", (s * 3.51, -6.03, 21.26), (0.787, 0.74, 0.798))
        m.ball("cream", (s * 3.51 - 0.22, -6.72, 21.47), (0.18, 0.14, 0.17), n=10)
    m.ball("saddle", (0, 0, 8.21), (7.37, 5.88, 8.21), n=28)
    m.ball("vellum", (0, -5.04, 8.18), (4.59, 1.82, 5.56), n=28)
    m.ball("saddle", (0, 0, 20.76), (8.94, 6.52, 7.56), n=32)
    m.ball("vellum", (0, -6.12, 18.71), (4.12, 2.13, 2.81), n=24)
    m.ball("espresso", (0, -8.181, 19.19), (1.46, 0.757, 0.98))
    m.tube(
        "espresso",
        [
            (-1.64, -7.85, 18.11),
            (-1, -7.93, 17.692),
            (0, -7.93, 17.54),
            (1, -7.93, 17.692),
            (1.64, -7.85, 18.11),
        ],
        0.105,
    )
    for s in (-1, 1):
        m.ball("wax", (s * 2.14, -5.07, 14.06), (2.13, 1.19, 1.47))
    m.ball("coral", (0, -5.52, 14.06), (1.19, 1.13, 1.19))
    m.anchor("grip", (0, 0, 13.77))


@personal("Baby bottle", "milk infant nursery feeding", 21, 28)
def baby_bottle(m):
    m.lathe(
        "cream",
        [(0, 2.64), (0.27, 3.11), (1.56, 3.11), (4.92, 2.86), (10.28, 3.12), (11.41, 2.91), (12.78, 2.13)],
    )
    m.disk("sky", (0, 0, 13.13), 2.62, 1.83)
    m.lathe(
        "vellum",
        [
            (13.84, 1.76),
            (14.27, 1.92),
            (15, 1.63),
            (15.66, 0.86),
            (16.26, 0.69),
            (17.46, 0.69),
            (17.86, 0.57),
            (18.01, 0.24),
        ],
    )
    for i in range(7):
        h = 2.31 + i * 1.21
        r = 2.911 + abs(h - 4.92) * (0.0744 if h < 4.92 else 0.0485)
        span = 0.19 if i % 2 else 0.33
        arc = [(r * sin(span * j / 8), -r * cos(span * j / 8)) for j in range(-8, 9)]
        m.prism("blue", arc + [(arc[-1][0], -2.48), (arc[0][0], -2.48)], h, 0.13)
    m.anchor("grip", (0, 0, 8.13))
