"""Original Banana Keeper artwork, built from vector primitives."""


def keeper(canvas, x=0, y=0, scale=1, look=0, drawing=False):
    def box(a, b, c, d):
        return x + a * scale, y + b * scale, x + c * scale, y + d * scale

    def line(coords, color, width=2):
        canvas.create_line(
            *[v for a, b in coords for v in (x + a * scale, y + b * scale)],
            fill=color,
            width=max(1, width * scale),
            smooth=True,
            capstyle="round",
            tags="keeper",
        )

    def oval(a, b, c, d, color):
        canvas.create_oval(*box(a, b, c, d), fill=color, outline="", tags="keeper")

    # Cloud, body, scarf, ears, face and golden crown.
    oval(15, 112, 141, 136, "#354e70")
    oval(10, 105, 147, 130, "#83bbb9")
    oval(25, 99, 126, 127, "#c4e3cd")
    line([(58, 91), (30, 103), (24, 90), (34, 84)], "#b67464", 7)
    oval(42, 68, 111, 122, "#653b49")
    oval(48, 69, 103, 116, "#a65958")
    line([(54, 101), (99, 101)], "#edc36c", 6)
    oval(34, 39, 62, 68, "#754557")
    oval(92, 39, 119, 68, "#754557")
    oval(37, 44, 56, 61, "#e79678")
    oval(96, 44, 115, 61, "#e79678")
    oval(46, 24, 108, 83, "#8d554e")
    oval(51, 39, 103, 78, "#f5b890")
    oval(58, 33, 78, 65, "#f5b890")
    oval(77, 33, 97, 65, "#f5b890")
    line([(48, 41), (63, 29), (77, 31), (88, 26), (105, 38)], "#eac261", 5)
    oval(74, 26, 82, 34, "#eb6d5d")
    for eye in (67, 88):
        oval(eye - 6, 46, eye + 6, 58, "#fff3d7")
        oval(eye - 2 + look, 49, eye + 3 + look, 56, "#242039")
    line([(70, 65), (77, 70), (85, 65)], "#8a454a", 2)
    oval(52, 58, 61, 62, "#e78275")
    oval(94, 58, 102, 62, "#e78275")
    # The banana is always carried. It tilts upward in drawing mode.
    line([(103, 86), (115, 77), (125, 82)], "#e99d72", 8)
    by = 63 if drawing else 77
    line([(121, by - 12), (128, by + 9), (143, by + 3), (146, by - 8)], "#936442", 11)
    line([(121, by - 11), (128, by + 7), (142, by + 2), (145, by - 8)], "#ffd76b", 7)
    line([(121, by - 12), (121, by - 15)], "#50877a", 3)
    if drawing:
        line([(145, by - 13), (149, by - 18)], "#f6a3af", 2)
