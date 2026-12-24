"""Kitchen and café props, including a cake in three compatible pieces or states."""

from math import sin, cos, hypot, pi, tau
from registry import category

kitchen = category("Kitchen and bakery")


def cherry(m):
    m.ball("wax", (0, 0, 0.84), (0.98, 0.95, 0.92))
    m.tube("suede", [(0, 0, 1.51), (0.23, 0, 2.44), (0.63, 0.05, 2.79)], 0.078)


def cake_layers(m, part):
    start, end = {
        "whole": (0, tau),
        "cut": (-3 * pi / 8, 11 * pi / 8),
        "slice": (-5 * pi / 8, -3 * pi / 8),
    }[part]
    for mat, r, h, z in (
        ("espresso", 9.97, 2.41, 1.205),
        ("cream", 10, 0.82, 2.82),
        ("plum", 9.99, 0.36, 3.41),
        ("espresso", 9.97, 2.41, 4.795),
        ("porcelain", 10.16, 0.79, 6.395),
    ):
        if part == "whole":
            m.disk(mat, (0, 0, z), r, h, n=80)
        else:
            n = 10 if part == "slice" else 70
            arc = [start + (end - start) * i / n for i in range(n + 1)]
            m.prism(mat, [(0, 0)] + [(r * cos(a), r * sin(a)) for a in arc], z, h)
    for i in range(8):
        if (i == 0 and part == "cut") or (i and part == "slice"):
            continue
        with m.at(rotate=(0, 0, i * 45)):
            with m.at((0, -7.41, 6.79)):
                for j in range(7):
                    with m.at(rotate=(0, 0, j * 360 / 7)):
                        m.ball("cream", (0.76, 0, 0.43), (0.87, 0.56, 0.68), (0, 18, 0), n=12)
                with m.at((0, 0, 0.74)):
                    cherry(m)
    m.anchor("slice", (0, 0, 0))


def round_cake(m, part):
    m.disk("porcelain", (0, 0, 0.482), 12.46, 0.964, n=72)
    m.hoop("brass", (0, 0, 0.91), 12.19, 0.18, segments=72)
    with m.at((0, 0, 0.964)):
        cake_layers(m, part)
    m.anchor("base", (0, 0, 0))


@kitchen("Cherry cake whole", "chocolate dessert party birthday bakery", 29, 19)
def cake(m):
    round_cake(m, "whole")


@kitchen("Cherry cake cut", "chocolate dessert party missing slice bakery", 29, 19)
def cut_cake(m):
    round_cake(m, "cut")


@kitchen("Cherry cake slice", "chocolate dessert wedge bakery", 33, 54)
def cake_slice(m):
    cake_layers(m, "slice")
    m.anchor("grip", (0, -5.64, 3.19))


@kitchen("Cherry cupcake", "vanilla pastry dessert muffin bakery", 21, 26)
def cupcake(m):
    m.lathe("pink", [(0, 2.56), (3.54, 3.44), (3.71, 3.51)], 32, smooth=False)
    for i in range(28):
        with m.at(rotate=(0, 0, 360 * i / 28)):
            m.rod("pink", (2.55, 0, 0.06), (3.53, 0, 3.71), 0.123, 8)
    m.ball("kraft", (0, 0, 3.66), (3.61, 3.61, 1.73), n=32)
    m.lathe("cream", [(4.39, 2.03), (5.24, 2.56), (6.28, 1.96), (7.04, 1.01), (7.24, 0.39)])
    m.tube(
        "cream",
        [
            ((2.71 - 0.029 * i) * cos(tau * i / 31), (2.71 - 0.029 * i) * sin(tau * i / 31), 4.81 + 0.028 * i)
            for i in range(77)
        ],
        0.664,
        n=12,
    )
    m.ball("cream", (2.71, 0, 4.81), (0.664, 0.664, 0.664))
    with m.at((0, 0, 7.17)):
        cherry(m)
    m.anchor("grip", (0, 0, 1.82))


@kitchen("Red apple", "fruit school snack kitchen", 24, 32)
def apple(m):
    m.lathe(
        "wax",
        [
            (0.44, 0.64),
            (0.03, 1.35),
            (0, 1.61),
            (0.34, 2.05),
            (1.12, 2.62),
            (3.26, 3.65),
            (4.24, 3.84),
            (5.16, 3.66),
            (5.95, 3.12),
            (6.61, 2.18),
            (6.67, 1.42),
            (6.39, 1.04),
            (5.84, 0.519),
            (5.73, 0.289),
        ],
        48,
    )
    m.tube("walnut", [(0, 0, 5.66), (0, 0.09, 6.89), (0.43, 0.18, 7.98)], 0.156)
    m.ball("leaf", (-1.13, 0.09, 7.71), (1.66, 0.83, 0.17), (26, 14, 0))
    m.anchor("grip", (0, 0, 3.56))


@kitchen("Country loaf", "bread bakery kitchen breakfast", 24, -24)
def loaf(m):
    crown = [(3.62, 6.97), (5.43, 6.46), (7.27, 5.26), (8.76, 3.45), (9.24, 1.67), (9.33, 0.28)]
    with m.at(scale=(1.78, 1, 1)):
        m.lathe("kraft", [(0, 4.61), (0.31, 5.91), (1.07, 6.84), *crown], 56)
    for i in (-1, 0, 1):
        score = []
        for step in range(-12, 13):
            y = step * 0.35
            x = 4.73 * i - 0.44 * y
            r = hypot(x / 1.78, y)
            z = next(
                (a + (b - a) * (u - r) / (u - v) for (a, u), (b, v) in zip(crown, crown[1:]) if r >= v), 9.33
            )
            score.append((x, y, z - 0.26 - 0.32 * (step / 12) ** 4))
        m.tube("vellum", score, 0.524, n=12)
    m.anchor("grip", (0, 0, 4.32))


@kitchen("Iced bun", "cinnamon roll pastry snack bakery", 34, 31)
def cinnamon_roll(m):
    m.lathe("kraft", [(0, 3.74), (0.26, 4.51), (0.93, 4.94), (2.96, 4.84), (3.39, 4.47), (3.47, 0.25)])

    def spiral(step, z):
        return [
            ((0.022 * i + 0.42) * cos(tau * i / step), (0.022 * i + 0.42) * sin(tau * i / step), z)
            for i in range(173)
        ]

    m.tube("leather", spiral(52, 3.37), 0.352)
    m.tube("cream", spiral(52, 3.67), 0.193)
    for end in (0, -1):
        m.ball("cream", spiral(52, 3.67)[end], (0.193, 0.193, 0.193), n=12)
    m.anchor("grip", (0, 0, 1.78))


@kitchen("Rolling pin", "baking kitchen wooden tool pastry", 29, -46)
def rolling_pin(m):
    m.rod("ash", (-13.84, 0, 3.11), (13.84, 0, 3.11), 3.11, n=40)
    for s in (-1, 1):
        with m.at((13.72 * s, 0, 3.11), (0, s * 90, 0)):
            m.lathe(
                "walnut",
                [
                    (0, 1.26),
                    (0.72, 1.94),
                    (1.43, 1.89),
                    (1.72, 1.23),
                    (4.76, 1.47),
                    (8.49, 1.69),
                    (9.36, 1.33),
                    (9.69, 0.79),
                ],
            )
            m.disk("brass", (0, 0, 0.66), 1.99, 0.19)
            m.anchor("left" if s < 0 else "right", (0, 0, 5.47))


@kitchen("Chopping board", "cutting board wood bakery prep kitchen", 37, 28)
def board(m):
    m.slab("oak", (0, 0, 1.21), (38.11, 26.18, 2.42), 3.18)
    m.slab("oak", (21.42, 0, 1.21), (11.21, 7.46, 2.38), 2.51)
    m.disk("suede", (24.63, 0, 2.401), 1.21, 0.049)
    m.hoop("brass", (24.63, 0, 2.46), 1.19, 0.179)
    m.anchor("grip", (22.79, 0, 1.21))
    m.surface("top", (0, 0, 2.42), 35, 23)


@kitchen("Stovetop coffee pot", "moka espresso coffee kettle cafe kitchen", 20, 24)
def coffee_pot(m):
    m.lathe("steel", [(0, 4.97), (0.46, 5.46), (1.23, 5.41), (7.66, 3.72), (8.31, 3.76)], 8, smooth=False)
    m.disk("black", (0, 0, 8.27), 3.76, 0.43)
    m.lathe("steel", [(8.41, 4.18), (9.12, 4.16), (16.84, 5.49), (17.26, 5.04)], 8, smooth=False)
    m.lathe("pewter", [(17.24, 5.51), (17.49, 5.47), (18.17, 2.12), (18.33, 1.46)], 8, smooth=False)
    m.lathe("graphite", [(18.26, 1.13), (18.92, 0.96), (19.94, 1.48), (20.34, 1.12)], 8, smooth=False)
    m.disk("brass", (0, -4.14, 5.46), 0.496, 0.98, (90, 0, 0))
    m.tube(
        "graphite",
        [
            (4.84, 0, 16.97),
            (8.04, 0, 17.12),
            (9.21, 0, 16.72),
            (9.91, 0, 15.42),
            (9.46, 0, 12.26),
            (8.47, 0, 8.44),
        ],
        1.02,
        n=10,
    )
    with m.at((-4.42, 0, 12.78), (90, 0, 0)):
        m.prism("steel", [(0.61, -2.48), (0.61, 4.13), (-3.64, 4.7)], 0, 2.46)
    m.anchor("grip", (9.61, 0, 12.78))
