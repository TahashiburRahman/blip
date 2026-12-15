"""Mirror a borderless canvas into a desktop silhouette, not a rectangular overlay."""

import ctypes as C
import re
import sys
from contextlib import contextmanager
from ctypes.util import find_library

from PIL import Image, ImageDraw, ImageFilter


@contextmanager
def windows_instance():
    """Allow only one mascot in the current Windows desktop session."""
    if sys.platform != "win32":
        yield True
        return

    from ctypes import wintypes

    kernel = C.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateMutexW
    create.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = (wintypes.HANDLE,)
    close.restype = wintypes.BOOL

    C.set_last_error(0)
    handle = create(None, False, r"Local\TahashiburRahman.Blip.Mascot")
    error = C.get_last_error()
    if not handle:
        raise C.WinError(error)
    try:
        yield error != 183  # ERROR_ALREADY_EXISTS
    finally:
        close(handle)


class _Rect(C.Structure):
    _fields_ = [
        ("x", C.c_short),
        ("y", C.c_short),
        ("width", C.c_ushort),
        ("height", C.c_ushort),
    ]


def mask_rectangles(mask):
    """Coalesce adjacent matching rows into X Shape rectangles."""
    width, height = mask.size
    data = mask.tobytes()
    active, result = {}, []
    for y in range(height):
        runs = {}
        for match in re.finditer(rb"[^\x00]+", data[y * width : (y + 1) * width]):
            left, right = match.span()
            start = active.pop((left, right), y)
            runs[left, right] = start
        result.extend((a, top, b - a, y - top) for (a, b), top in active.items())
        active = runs
    result.extend((a, top, b - a, height - top) for (a, b), top in active.items())
    return result


class _XShape:
    def __init__(self, screen):
        x = C.CDLL(find_library("X11") or "libX11.so.6")
        ext = C.CDLL(find_library("Xext") or "libXext.so.6")
        self.x, self.ext = x, ext
        x.XOpenDisplay.argtypes = [C.c_char_p]
        x.XOpenDisplay.restype = C.c_void_p
        x.XFlush.argtypes = x.XCloseDisplay.argtypes = [C.c_void_p]
        ext.XShapeQueryVersion.argtypes = [
            C.c_void_p,
            C.POINTER(C.c_int),
            C.POINTER(C.c_int),
        ]
        ext.XShapeCombineRectangles.argtypes = [
            C.c_void_p,
            C.c_ulong,
            C.c_int,
            C.c_int,
            C.c_int,
            C.POINTER(_Rect),
            C.c_int,
            C.c_int,
            C.c_int,
        ]
        ext.XShapeCombineRectangles.restype = None
        self.display = x.XOpenDisplay(screen.encode())
        if not self.display:
            raise RuntimeError("Cannot open Blip's X11 display.")
        major, minor = C.c_int(), C.c_int()
        if not ext.XShapeQueryVersion(self.display, C.byref(major), C.byref(minor)):
            self.close()
            raise RuntimeError("Blip requires the X11 Shape extension.")
        self.kinds = (0, 2) if (major.value, minor.value) >= (1, 1) else (0,)
        self.previous = None

    def apply(self, top, mask):
        # Tk owns both a wrapper and a client. Shape both after mapping.
        frame = int(str(top.tk.call("wm", "frame", top._w)), 0)
        windows = {frame, top.winfo_id()} - {0}
        state = windows, mask.tobytes()
        if self.previous == state:
            return
        # Inset by one pixel to avoid key-color fringes at Tk/Pillow raster edges.
        runs = mask_rectangles(mask.filter(ImageFilter.MinFilter(3)))
        rectangles = (_Rect * len(runs))(*(_Rect(*run) for run in runs))
        for window in windows:
            for kind in self.kinds:  # ShapeBounding and ShapeInput
                self.ext.XShapeCombineRectangles(
                    self.display, window, kind, 0, 0, rectangles, len(runs), 0, 0
                )
        self.x.XFlush(self.display)
        self.previous = state

    def close(self):
        if self.display:
            self.x.XCloseDisplay(self.display)
            self.display = None


class ShapeAdapter:
    """Draw filled primitives through this adapter; place text over filled areas."""

    def __init__(self, canvas, width, height):
        self.canvas = canvas
        self.mask = Image.new("L", (width, height))
        self.ink = ImageDraw.Draw(self.mask)
        self.backend = canvas.tk.call("tk", "windowingsystem")
        self.xshape = None
        self.configured = False

    def reset(self, size=None):
        self.canvas.delete("all")
        if size is not None and size != self.mask.size:
            self.mask = Image.new("L", size)
            self.ink = ImageDraw.Draw(self.mask)
        else:
            self.mask.paste(0, (0, 0, *self.mask.size))

    def _coords(self, coords):
        def flatten(values):
            for value in values:
                if isinstance(value, (list, tuple)):
                    yield from flatten(value)
                else:
                    yield round(float(value))

        return tuple(flatten(coords))

    def create_oval(self, *coords, **kw):
        item = self.canvas.create_oval(*coords, **kw)
        self.ink.ellipse(self._coords(coords), fill=255)
        return item

    def create_rectangle(self, *coords, **kw):
        item = self.canvas.create_rectangle(*coords, **kw)
        self.ink.rectangle(self._coords(coords), fill=255)
        return item

    def create_polygon(self, *coords, **kw):
        item = self.canvas.create_polygon(*coords, **kw)
        self.ink.polygon(self._coords(coords), fill=255)
        return item

    def create_line(self, *coords, **kw):
        item = self.canvas.create_line(*coords, **kw)
        values = self._coords(coords)
        points = list(zip(values[::2], values[1::2]))
        if kw.get("smooth") and len(points) > 2:
            # Match Tk's parabolic spline through successive segment midpoints.
            path = [points[0]]
            for i, control in enumerate(points[1:-1], 1):
                start = path[-1]
                end = points[i + 1]
                if i < len(points) - 2:
                    end = tuple((a + b) / 2 for a, b in zip(control, end))
                for step in range(1, 13):
                    t = step / 12
                    path.append(
                        tuple(
                            (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c
                            for a, b, c in zip(start, control, end)
                        )
                    )
            points = path
        width = max(1, round(kw.get("width", 1)))
        self.ink.line(points, fill=255, width=width, joint="curve")
        if kw.get("capstyle") == "round":
            r = width / 2
            for x, y in (points[0], points[-1]):
                self.ink.ellipse((x - r, y - r, x + r, y + r), fill=255)
        return item

    def create_text(self, *args, **kw):
        return self.canvas.create_text(*args, **kw)

    def apply(self, toplevel):
        if self.backend == "x11":
            if not toplevel.winfo_ismapped():
                return
            if self.xshape is None:
                self.xshape = _XShape(toplevel.winfo_screen())
            self.xshape.apply(toplevel, self.mask)
        elif self.backend == "win32" and not self.configured:
            toplevel.attributes("-toolwindow", True)
            toplevel.attributes("-transparentcolor", self.canvas.cget("background"))
            self.configured = True
        elif self.backend == "aqua" and not self.configured:
            toplevel.attributes("-transparent", True)
            toplevel.configure(background="systemTransparent")
            self.canvas.configure(background="systemTransparent")
            self.configured = True

    def close(self):
        if self.xshape:
            self.xshape.close()
            self.xshape = None
