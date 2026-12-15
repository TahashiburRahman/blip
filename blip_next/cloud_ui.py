"""Portable Canvas controls for the shaped Cloud Room."""

import sys
import tkinter as tk
from math import cos, pi, sin
from tkinter import font as tkfont

PAPER, INK, MUTED = "#fff9eb", "#27203a", "#544763"
FIELD, EDGE = "#f3edf9", "#b8a7c9"
BUTTON, BUTTON_HOVER, BUTTON_DOWN = "#e9ddf7", "#d8c4f2", "#c8afea"
FOCUS, DISABLED = "#633ba2", "#756781"
FONT = "Segoe UI" if sys.platform == "win32" else "TkDefaultFont"


def capsule(canvas, x1, y1, x2, y2, radius, **options):
    radius = max(0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    arcs = (
        (x2 - radius, y1 + radius, -pi / 2),
        (x2 - radius, y2 - radius, 0),
        (x1 + radius, y2 - radius, pi / 2),
        (x1 + radius, y1 + radius, pi),
    )
    coords = [
        value
        for x, y, start in arcs
        for step in range(9)
        for theta in [start + step * pi / 16]
        for value in (x + radius * cos(theta), y + radius * sin(theta))
    ]
    return canvas.create_polygon(*coords, **options)


class Pill(tk.Canvas):
    """A rounded, dark-text target: same rendering on Windows and Linux."""

    def __init__(self, parent, text, command, *, primary=False):
        self.title, self.command = text, command
        self.primary = primary
        self.disabled = self.hover = self.down = self.focused = False
        self.face = tkfont.Font(root=parent, family=FONT, size=10, weight="bold")
        height = max(31, self.face.metrics("linespace") + 12)
        super().__init__(
            parent,
            bg=PAPER,
            height=height,
            width=self.face.measure(text) + 22,
            bd=0,
            highlightthickness=0,
            takefocus=True,
            cursor="hand2",
        )
        for event in ("<Configure>", "<Enter>", "<Leave>", "<FocusIn>", "<FocusOut>"):
            self.bind(event, self.change)
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<ButtonRelease-1>", self.release)
        self.bind("<Return>", self.key)
        self.bind("<space>", self.key)

    def change(self, event):
        if event.type == tk.EventType.Enter:
            self.hover = True
        elif event.type == tk.EventType.Leave:
            self.hover = False
        elif event.type == tk.EventType.FocusIn:
            self.focused = True
        elif event.type == tk.EventType.FocusOut:
            self.focused = self.down = False
        self.paint()

    def paint(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 4 or h <= 4:
            return
        self.delete("all")
        fill = BUTTON_DOWN if self.down else BUTTON_HOVER if self.hover else BUTTON
        if self.disabled:
            fill = "#ece4ef"
        elif self.primary and not (self.down or self.hover):
            fill = "#f8de9b"
        capsule(
            self,
            2,
            2,
            w - 2,
            h - 2,
            h / 2,
            fill=fill,
            outline=FOCUS if self.focused else "",
            width=2 if self.focused else 0,
        )
        self.create_text(
            w / 2,
            h / 2,
            text=self.title,
            font=self.face,
            fill=DISABLED if self.disabled else INK,
        )

    def cget(self, key):
        if key == "text":
            return self.title
        return super().cget(key)

    def configure(self, cnf=None, **kw):
        if "state" in kw:
            self.disabled = kw.pop("state") == "disabled"
            self.down = False
            self.paint()
            if not kw and cnf is None:
                return None
        return super().configure(cnf, **kw)

    def press(self, _event):
        if not self.disabled:
            self.focus_set()
            self.down = True
            self.paint()

    def release(self, event):
        hit = (
            self.down
            and 0 <= event.x < self.winfo_width()
            and 0 <= event.y < self.winfo_height()
        )
        self.down = False
        self.paint()
        if hit:
            self.invoke()

    def key(self, _event):
        self.invoke()
        return "break"

    def invoke(self):
        if not self.disabled:
            return self.command()


class SoftField(tk.Canvas):
    """A rounded surround around a real text widget: normal selection/IME work."""

    def __init__(self, parent, widget, *, height, **kw):
        super().__init__(parent, bg=PAPER, height=height, bd=0, highlightthickness=0)
        self.editor = widget(
            self,
            bg=FIELD,
            fg=INK,
            bd=0,
            highlightthickness=0,
            relief="flat",
            font=(FONT, 11),
            **kw,
        )
        self.window = self.create_window(13, 7, anchor="nw", window=self.editor)
        self.bind("<Configure>", self.paint)
        self.editor.bind("<FocusIn>", self.paint)
        self.editor.bind("<FocusOut>", self.paint)

    def paint(self, _event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 30 or h <= 14:
            return
        self.delete("field-rim")
        rim = capsule(
            self,
            1,
            1,
            w - 1,
            h - 1,
            18,
            fill=FIELD,
            outline=FOCUS if self.focus_get() is self.editor else EDGE,
            width=2,
            tags="field-rim",
        )
        self.tag_lower(rim)
        self.itemconfigure(self.window, width=w - 26, height=h - 14)


def style_sketch(canvas):
    def paint(event):
        canvas.delete("sketch-rim")
        item = capsule(
            canvas,
            1,
            1,
            event.width - 1,
            event.height - 1,
            20,
            fill=FIELD,
            outline=EDGE,
            width=2,
            tags="sketch-rim",
        )
        canvas.tag_lower(item)

    canvas.bind("<Configure>", paint)
