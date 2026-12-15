"""Classic Blip Wukong rig, adapted from the project's v0.1.1 Canvas artwork."""

import math

PET_SIZE = (172, 187)


def rounded_contour(points, rounds=2):
    """Soften the cloud rim with the same vertices in Tk and its hit mask."""
    pts = list(points)
    for _ in range(rounds):
        smooth = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            smooth.extend(
                (
                    (0.78 * a[0] + 0.22 * b[0], 0.78 * a[1] + 0.22 * b[1]),
                    (0.22 * a[0] + 0.78 * b[0], 0.22 * a[1] + 0.78 * b[1]),
                )
            )
        pts = smooth
    return pts


class _Brush:
    def __init__(self, canvas):
        self.canvas = canvas

    @staticmethod
    def point(x, y):
        return 86 + x * 0.96, 49 + y * 0.96

    def points(self, coords):
        return [value for x, y in coords for value in self.point(x, y)]

    def oval(self, box, color):
        x1, y1, x2, y2 = box
        self.canvas.create_oval(
            *self.point(x1, y1),
            *self.point(x2, y2),
            fill=color,
            outline="",
            tags="keeper",
        )

    def polygon(self, points, color):
        self.canvas.create_polygon(
            *self.points(points), fill=color, outline="", tags="keeper"
        )

    def line(self, points, color, width=2):
        self.canvas.create_line(
            *self.points(points),
            fill=color,
            width=width * 0.96,
            capstyle="round",
            smooth=True,
            tags="keeper",
        )


def keeper(canvas, look=0, drawing=False, phase=0):
    p = _Brush(canvas)
    now = phase
    cx, cy = 0, 0
    direction = 1
    gold, dark, fur, skin = "#f6c65a", "#75442d", "#ad6336", "#ffdda0"

    def oval(x1, y1, x2, y2, color):
        p.oval((cx + x1, cy + y1, cx + x2, cy + y2), color)

    def points(coords):
        return [(cx + x * direction, cy + y) for x, y in coords]

    # Curled tail, red scarf, and swinging feet behind the body.
    p.line(
        points([(-22, 67), (-44, 60), (-52, 42), (-44, 31), (-33, 36), (-37, 45)]),
        dark,
        10,
    )
    p.line(
        points([(-22, 67), (-44, 60), (-52, 42), (-44, 31), (-33, 36), (-37, 45)]),
        fur,
        6,
    )
    flutter = math.sin(now * 6) * 5
    p.polygon(
        points([(-14, 29), (-53, 31 + flutter), (-43, 43 + flutter), (-18, 41)]),
        "#d94d4e",
    )
    p.polygon(
        points([(-16, 36), (-47, 50 + flutter), (-38, 55 + flutter), (-11, 44)]),
        "#a93640",
    )
    step = math.sin(now * 6) * 3
    oval(-27, 71 + step, -5, 94 + step, dark)
    oval(6, 73 - step, 29, 94 - step, dark)
    oval(-26, 86 + step, -3, 97 + step, "#dc6b48")
    oval(8, 86 - step, 34, 97 - step, "#dc6b48")
    # Golden tunic, belt, arms, and a small central jade clasp.
    oval(-28, 28, 28, 83, dark)
    oval(-25, 29, 25, 80, gold)
    oval(-16, 36, 16, 73, "#ffe09a")
    p.line(points([(-25, 68), (25, 68)]), "#c74542", 8)
    oval(-5, 63, 5, 73, "#439e8d")
    p.line(points([(-20, 40), (-32, 58), (-20, 61)]), fur, 12)
    p.line(points([(20, 40), (39, 49), (48, 38)]), fur, 12)
    # Keep the original staff silhouette, with a small walking sway.
    angle = (-0.12 + 0.045 * math.sin(now * 6)) * direction
    pivot = (cx + 49 * direction, cy + 37)
    vx, vy = math.sin(angle), math.cos(angle)
    endpoints = [
        (pivot[0] + vx * length, pivot[1] + vy * length) for length in (-70, 70)
    ]
    p.line(endpoints, "#9a611f", 7)
    p.line(endpoints, gold, 4)
    for sign in (-1, 1):
        p.line(
            [
                (pivot[0] + vx * length * sign, pivot[1] + vy * length * sign)
                for length in (52, 69)
            ],
            "#ffe59b",
            8,
        )
    oval(41 * direction - 7, 30, 41 * direction + 7, 44, skin)
    # The same Wukong still carries his staff; the banana is the new drawing tool.
    lift = 16 if drawing else 0
    p.line(points([(-22, 46), (-31, 57), (-47, 56 - lift)]), fur, 9)
    p.line(
        points(
            [(-65, 49 - lift), (-55, 64 - lift), (-42, 63 - lift), (-32, 53 - lift)]
        ),
        "#8a481f",
        10,
    )
    p.line(
        points(
            [(-65, 49 - lift), (-55, 63 - lift), (-43, 62 - lift), (-32, 53 - lift)]
        ),
        "#ffcf59",
        7,
    )
    p.line(points([(-61, 54 - lift), (-55, 60 - lift), (-45, 59 - lift)]), "#fff0a3", 2)
    p.line(points([(-65, 49 - lift), (-67, 45 - lift)]), "#74734c", 3)
    oval(-51, 51 - lift, -41, 61 - lift, skin)
    # Ears, fur cap, heart-shaped face, and the Monkey King's golden circlet.
    oval(-39, -14, -19, 10, dark)
    oval(19, -14, 39, 10, dark)
    oval(-35, -10, -22, 6, "#e8a56d")
    oval(22, -10, 35, 6, "#e8a56d")
    oval(-30, -35, 30, 30, dark)
    oval(-28, -33, 28, 28, fur)
    p.polygon(points([(-20, -27), (-15, -43), (-3, -34), (6, -44), (12, -29)]), fur)
    oval(-23, -19, 3, 13, skin)
    oval(-3, -19, 23, 13, skin)
    oval(-18, -4, 18, 25, skin)
    p.line([(cx - 26, cy - 23), (cx + 26, cy - 23)], gold, 7)
    p.line(
        [
            (cx - 7, cy - 23),
            (cx - 6, cy - 29),
            (cx, cy - 31),
            (cx + 6, cy - 29),
            (cx + 7, cy - 23),
        ],
        "#fff0b2",
        3,
    )
    # White eyes remain distinct; pupils follow the nearby global cursor.
    gx, gy = look * 2, 0
    blink = bool(now and int(now * 10) % 57 == 0)
    for eye_x in (-10, 10):
        if blink:
            p.line([(cx + eye_x - 5, cy - 3), (cx + eye_x + 5, cy - 3)], dark, 2)
        else:
            oval(eye_x - 6, -11, eye_x + 6, 3, "#fffdf7")
            oval(eye_x - 2.8 + gx, -7 + gy, eye_x + 2.8 + gx, -0.5 + gy, "#273343")
            oval(eye_x - 1.5 + gx, -6 + gy, eye_x + gx, -4.5 + gy, "#ffffff")
    oval(-23, 5, -14, 10, "#f4aa7c")
    oval(14, 5, 23, 10, "#f4aa7c")
    oval(-3, 3, 3, 8, "#bd754a")
    p.line([(cx - 8, cy + 13), (cx, cy + 17), (cx + 8, cy + 13)], dark, 2)
    # The cloud rides along with Blip, with a cool rim and warm highlights.
    oval(-67, 108, 69, 128, "#a4c6db")
    for box in (
        (-69, 98, -19, 123),
        (-44, 86, 12, 124),
        (-4, 94, 50, 125),
        (29, 103, 71, 124),
    ):
        oval(*box, "#eaf7ff")
    p.line(
        [(cx - 50, cy + 112), (cx - 31, cy + 116), (cx - 14, cy + 111)], "#c0dce9", 2
    )
    p.line(
        [(cx + 15, cy + 114), (cx + 29, cy + 119), (cx + 47, cy + 115)], "#c0dce9", 2
    )
