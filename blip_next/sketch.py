"""Tiny, offline shape-based sketch embellishments (not image generation)."""

from math import cos, hypot, pi, sin, tau

MANUAL_INK = "#916229"
REMIX_INK = ("#72499e", "#356c72", "#a1496a")
SPARK = (
    (0, -1),
    (0.20, -0.24),
    (1, 0),
    (0.20, 0.24),
    (0, 1),
    (-0.20, 0.24),
    (-1, 0),
    (-0.20, -0.24),
    (0, -1),
)


def scatter(points, x, y, sx, sy):
    return [(round(x + px * sx), round(y + py * sy)) for px, py in points]


def loop(x, y, rx, ry, start=0, stop=tau):
    return [
        (round(x + rx * cos(a)), round(y + ry * sin(a)))
        for i in range(25)
        for a in [start + (stop - start) * i / 24]
    ]


def embellish(strokes, width, height, round_number=0):
    """Choose an accent from width/height, closure, and slope of the user's ink."""
    w, h = max(80, width), max(80, height)
    recent = [line for line in strokes[-8:] if len(line) > 1]
    all_points = [pt for line in recent for pt in line]
    if not all_points:
        x, y = w / 2, h / 2
        if round_number % 2:
            return "Lantern", [
                loop(x, y, 27, 34),
                scatter([(0, -1), (0, 1), (-0.4, 1), (0.5, 1)], x, y + 30, 13, 11),
            ]
        return "Night kite", [
            scatter(
                [(0, -1), (1, 0), (0, 1), (-1, 0), (0, -1)], x - 12, y - 10, 25, 32
            ),
            scatter([(0, -1), (-0.3, 0), (0.5, 0.4), (0.1, 1)], x - 12, y + 37, 22, 15),
        ]

    min_x, max_x = min(p[0] for p in all_points), max(p[0] for p in all_points)
    min_y, max_y = min(p[1] for p in all_points), max(p[1] for p in all_points)
    dx, dy = max_x - min_x, max_y - min_y
    x = max(32, min(w - 32, (min_x + max_x) / 2))
    y = max(32, min(h - 32, (min_y + max_y) / 2))
    last = recent[-1]
    closure = hypot(last[-1][0] - last[0][0], last[-1][1] - last[0][1])
    side = 1 if x < w / 2 else -1
    sx = max(17, min(w - 17, x + side * (min(74, dx / 2 + 25))))
    sy = max(17, min(h - 17, y - min(57, dy / 2 + 22)))

    if dx >= 16 and dy >= 16 and closure < max(dx, dy) * 0.24 and len(last) >= 7:
        if round_number % 2:
            return "Planet sketch", [
                loop(x, y + 2, min(dx * 0.62 + 9, x - 4, w - x - 4), 8),
                scatter(SPARK, sx, sy, 8, 8),
            ]
        return "Moon sketch", [
            loop(sx, sy, 12, 12, pi * 0.25, pi * 1.7),
            scatter(SPARK, max(9, min(w - 9, sx + side * 15)), sy, 7, 7),
        ]
    if dx > max(14, dy * 1.5):
        return "Wind trail", [
            scatter(
                [
                    (-1, 0.3),
                    (-0.35, -0.43),
                    (0.2, -0.52),
                    (0.84, -0.17),
                    (1, -0.48),
                    (0.76, -0.85),
                ],
                x,
                sy - 3 if sy > 17 else sy + 9,
                min(38, x - 7, w - x - 7),
                12,
            ),
            scatter(SPARK, sx, min(h - 12, sy + 19), 8, 8),
        ]
    if dy > max(14, dx * 1.5):
        return "Leaf flourish", [
            scatter(
                [
                    (0, 0.8),
                    (0.13, -0.23),
                    (0.85, -0.91),
                    (1, -0.57),
                    (0.78, 0.14),
                    (0, 0.8),
                ],
                x,
                y - 7,
                22 * side,
                21,
            ),
            scatter(
                [
                    (0, 0.85),
                    (-0.21, -0.29),
                    (-0.8, -0.8),
                    (-1, -0.4),
                    (-0.7, 0.27),
                    (0, 0.85),
                ],
                x,
                y + 13,
                18 * side,
                17,
            ),
        ]
    return ("Comet accent" if round_number % 2 else "Spark trail"), [
        scatter(SPARK, sx, sy, 11, 12),
        scatter(
            [(-1, 0.7), (-0.5, 0.17), (0, -0.14), (0.69, -0.2), (1, -0.51)],
            max(24, min(w - 24, sx)),
            min(h - 12, sy + 22),
            20 * side,
            10,
        ),
    ]
