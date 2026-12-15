"""Blip 2.0: small Tk companion with explicitly invoked tools."""

import argparse
import os
import sys
import time
import tkinter as tk
from http.client import HTTPException
from queue import Empty, SimpleQueue
from threading import Thread

from .art import PET_SIZE, keeper, rounded_contour
from .engine import QUESTIONS, Focus, Guess, ask_local, clean_query, wiki_search
from .motion import Motion
from .native import ShapeAdapter
from .tray import start_windows_tray

VERSION = "2.0.0-alpha.6"
BG, PANEL, INK, MUTED = "#fff9ea", "#fff9ea", "#34253e", "#64566a"
GOLD, JADE, LILAC = "#85592a", "#375d54", "#9275be"
MENU_SIZE = (244, 135)
ROOM_HEIGHTS = {"Home": 288, "Guess": 273, "Draw": 368, "Ask": 365}
ROOM_TITLES = {
    "Home": "Cloud Focus",
    "Guess": "Guess",
    "Draw": "Banana ink",
    "Ask": "Ask",
}
DOODLES = (
    (
        (136, 127),
        (112, 115),
        (109, 97),
        (125, 80),
        (148, 80),
        (151, 66),
        (176, 55),
        (197, 60),
        (214, 80),
        (237, 73),
        (263, 86),
        (274, 107),
        (264, 126),
        (136, 127),
    ),
    (
        (217, 146),
        (225, 161),
        (242, 165),
        (230, 177),
        (233, 195),
        (217, 187),
        (200, 195),
        (203, 177),
        (191, 165),
        (210, 161),
        (217, 146),
    ),
)


class App:
    def __init__(self, root, quiet=False):
        self.root = root
        self.root.withdraw()  # Tk owner stays hidden for the entire session.
        self.focus = Focus()
        self.motion = Motion()
        self.guess = Guess()
        self.room, self.mode = None, "Roam"
        self.quiet = quiet
        self.closed, self.busy = False, False
        self.drag, self.manual_stroke = None, None
        self.pet_size = PET_SIZE
        self.last_xy, self.draw_phase = None, 0
        self.responses = SimpleQueue()
        self.tray_events = SimpleQueue()
        self.tray = None
        self.paths = []
        self.ink_items = {}
        self.draw_generation = 0
        self.status = tk.StringVar(value="Ready")
        self.query = tk.StringVar()
        self.root.title("Blip background")
        self.root.protocol("WM_DELETE_WINDOW", self.hide_cloud)

        self.pet = tk.Toplevel(root)
        self.pet.withdraw()
        self.pet.title("Blip mascot")
        self.pet.protocol("WM_DELETE_WINDOW", self.quit)
        self.pet.overrideredirect(True)
        self.pet.attributes("-topmost", True)
        pet_bg = "#030102"
        self.pet_canvas = tk.Canvas(
            self.pet,
            width=self.pet_size[0],
            height=self.pet_size[1],
            highlightthickness=0,
            bg=pet_bg,
        )
        self.pet_canvas.pack()
        self.pet_shape = ShapeAdapter(self.pet_canvas, *self.pet_size)
        self.pet.bind("<Map>", self.on_pet_map)
        self.pet_canvas.bind("<ButtonPress-1>", self.pet_press)
        self.pet_canvas.bind("<B1-Motion>", self.pet_move)
        self.pet_canvas.bind("<ButtonRelease-1>", self.pet_release)
        self.pet_canvas.bind("<Button-3>", self.pet_menu)
        self.menu = tk.Menu(self.pet, tearoff=False)
        self.menu.add_command(label="Show cloud", command=self.show_cloud)
        for room in ("Guess", "Draw", "Ask"):
            self.menu.add_command(
                label=room, command=lambda name=room: self.reveal_room(name)
            )
        self.menu.add_separator()
        for mode in ("Perch", "Roam", "Follow cursor"):
            self.menu.add_command(
                label=mode, command=lambda value=mode: self.set_mode(value)
            )
        self.menu.add_separator()
        self.menu.add_command(
            label="Cloud Focus", command=lambda: self.reveal_room("Home")
        )
        self.menu.add_command(label="Quit Blip", command=self.quit)
        self.cloud_open = False
        self.make_cloud(pet_bg)
        self.place_pet(30, self.pet.winfo_screenheight() - 220)
        keeper(self.pet_shape)
        self.pet_shape.apply(self.pet)
        self.pet.deiconify()
        if sys.platform == "win32":
            self.tray = start_windows_tray(self.tray_events)
        self.tick()

    def label(
        self, parent, text, *, size=10, fg=INK, bold=False, variable=None, wrap=350
    ):
        return tk.Label(
            parent,
            text=text,
            textvariable=variable,
            fg=fg,
            bg=parent.cget("bg"),
            font=("TkDefaultFont", size, "bold" if bold else "normal"),
            wraplength=wrap,
            justify="left",
            anchor="w",
        )

    def button(self, parent, text, callback):
        return tk.Button(
            parent,
            text=text,
            command=callback,
            bg="#ede2cc",
            fg=INK,
            activebackground="#d5e6d9",
            activeforeground=INK,
            relief="flat",
            padx=9,
            pady=4,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=parent.cget("bg"),
            highlightcolor=GOLD,
            takefocus=True,
        )

    def on_pet_map(self, event):
        if event.widget is self.pet:
            self.pet_shape.apply(self.pet)

    def on_cloud_map(self, event):
        if event.widget is self.cloud:
            self.cloud_shape.apply(self.cloud)

    def make_cloud(self, transparent_bg):
        cloud = self.cloud = tk.Toplevel(self.root)
        cloud.withdraw()
        cloud.title("Blip cloud options")
        cloud.overrideredirect(True)
        cloud.attributes("-topmost", True)
        cloud.protocol("WM_DELETE_WINDOW", self.hide_cloud)
        surface = self.cloud_surface = tk.Canvas(
            cloud, width=244, height=135, bg=transparent_bg, highlightthickness=0
        )
        surface.pack(fill="both", expand=True)
        self.cloud_shape = ShapeAdapter(surface, *MENU_SIZE)
        self.cloud_actions = {}
        self.detail = None
        self.cloud_size = MENU_SIZE
        cloud.bind("<Map>", self.on_cloud_map)
        cloud.bind("<Escape>", lambda _event: self.hide_cloud())
        self.paint_menu()

    def paint_outline(self, outline):
        pts = rounded_contour(outline)
        self.cloud_shape.create_polygon(
            *[v for x, y in pts for v in (x, y + 3)], fill="#accbdc"
        )
        self.cloud_shape.create_polygon(*[v for x, y in pts for v in (x, y)], fill=BG)

    def reset_cloud_surface(self, size):
        for child in self.cloud_surface.winfo_children():
            child.destroy()
        self.cloud_actions = {}
        self.detail = None
        self.cloud_size = size
        self.outline_state = None
        self.cloud_surface.configure(width=size[0], height=size[1])
        self.cloud_shape.reset(size)

    def paint_menu(self):
        self.reset_cloud_surface(MENU_SIZE)
        surface = self.cloud_surface
        outline = [
            (17, 94),
            (5, 84),
            (5, 35),
            (14, 20),
            (30, 15),
            (43, 10),
            (66, 8),
            (83, 4),
            (152, 4),
            (170, 9),
            (196, 6),
            (222, 14),
            (234, 27),
            (239, 37),
            (239, 83),
            (232, 97),
            (213, 107),
            (138, 107),
            (119, 129),
            (110, 107),
            (33, 107),
        ]
        self.paint_outline(outline)
        surface.create_text(
            122,
            24,
            text="WHAT SHALL WE DO?",
            fill="#50435d",
            font=("TkDefaultFont", 9, "bold"),
        )
        actions = (
            ("Ask", lambda: self.reveal_room("Ask")),
            ("Guess", lambda: self.reveal_room("Guess")),
            ("Draw", lambda: self.reveal_room("Draw")),
            ("Focus", lambda: self.reveal_room("Home")),
        )
        for index, (label, command) in enumerate(actions):
            btn = tk.Button(
                surface,
                text=label,
                command=command,
                bg="#eee6d6",
                fg=BG,
                activebackground="#d5e6d9",
                activeforeground=INK,
                relief="flat",
                takefocus=True,
                highlightthickness=1,
                highlightbackground=BG,
                highlightcolor="#80619f",
            )
            surface.create_window(
                70 + (index % 2) * 104,
                51 + (index // 2) * 33,
                width=93,
                height=28,
                window=btn,
            )
            self.cloud_actions[label] = btn

    def refresh_cloud(self):
        self.place_pet(*self.last_xy)
        self.place_cloud()
        self.cloud_shape.apply(self.cloud)

    def place_cloud(self):
        x, y = self.last_xy
        width, height = self.cloud_size
        screen = self.pet.winfo_screenwidth()
        left = max(0, min(max(0, screen - width), x + (self.pet_size[0] - width) // 2))
        if self.detail is not None:
            tail = max(55, min(width - 55, x + self.pet_size[0] // 2 - left))
            state = width, height, tail
            if state != self.outline_state:
                self.paint_detail_outline(width, height, tail)
                self.outline_state = state
                self.cloud_shape.apply(self.cloud)
        self.cloud.geometry(f"{width}x{height}+{left}+{max(0, y - height + 1)}")

    def show_cloud(self):
        if not self.cloud_open:
            self.cloud_open = True
            self.room = None
            self.paint_menu()
        self.refresh_cloud()
        self.cloud.deiconify()
        self.cloud.lift()

    def hide_cloud(self):
        self.manual_stroke = None
        self.cloud_open = False
        self.cloud.withdraw()

    def back_to_cloud(self):
        self.manual_stroke = None
        self.room = None
        self.paint_menu()
        self.refresh_cloud()
        self.cloud.focus_set()

    def reveal_room(self, name):
        self.show_cloud()
        self.open_room(name)
        if name == "Ask":
            self.query_entry.focus_force()
        else:
            self.cloud.focus_set()

    def paint_detail(self, name):
        # A tool page grows the same silhouette, never a second Toplevel.
        scale = max(1, float(self.cloud.tk.call("tk", "scaling")) / (4 / 3))
        width = min(round(438 * min(scale, 1.5)), self.pet.winfo_screenwidth())
        height = ROOM_HEIGHTS[name]
        self.reset_cloud_surface((width, height))
        self.detail = tk.Frame(self.cloud_surface, bg=BG)
        self.detail.place(x=19, y=25, width=width - 38, height=height - 65)
        header = tk.Frame(self.detail, bg=BG)
        header.pack(fill="x", pady=(0, 13))
        self.button(header, "‹ All tools", self.back_to_cloud).pack(side="left")
        self.label(header, ROOM_TITLES[name], size=12, bold=True).pack(
            side="left", padx=11
        )
        self.button(header, "Close", self.hide_cloud).pack(side="right")
        self.content = tk.Frame(self.detail, bg=PANEL)
        self.content.pack(fill="both", expand=True)
        self.size_detail(height)

    def size_detail(self, height):
        width = self.cloud_size[0]
        self.cloud_size = width, height
        self.cloud_surface.configure(height=height)
        self.detail.place_configure(height=height - 65)
        self.refresh_cloud()

    def paint_detail_outline(self, width, height, tail):
        self.cloud_shape.reset((width, height))
        mid = width // 2
        shape = [
            (21, height - 32),
            (5, height - 49),
            (5, 42),
            (11, 25),
            (28, 14),
            (53, 14),
            (mid - 102, 9),
            (mid - 73, 11),
            (mid - 42, 4),
            (mid + 19, 4),
            (mid + 51, 11),
            (mid + 80, 8),
            (width - 49, 8),
            (width - 24, 13),
            (width - 9, 25),
            (width - 5, 46),
            (width - 5, height - 50),
            (width - 17, height - 34),
            (width - 35, height - 29),
            (tail + 16, height - 29),
            (tail - 4, height - 7),
            (tail - 12, height - 29),
            (35, height - 29),
        ]
        self.paint_outline(shape)

    def fit_detail(self):
        self.cloud.update_idletasks()
        height = max(ROOM_HEIGHTS[self.room], self.detail.winfo_reqheight() + 77)
        height = min(self.pet.winfo_screenheight(), height)
        if height != self.cloud_size[1]:
            self.size_detail(height)

    def open_room(self, name):
        if self.closed:
            return
        self.manual_stroke = None
        if self.detail is None or name != self.room:
            self.paint_detail(name)
        self.room = name
        for child in self.content.winfo_children():
            child.destroy()
        getattr(self, "room_" + name.lower())()
        self.fit_detail()

    def room_home(self):
        self.label(
            self.content, "", variable=self.status, size=14, fg=JADE, bold=True
        ).pack(anchor="w")
        self.label(
            self.content,
            "Keep Blip still while you focus, or choose how he moves.",
            fg=MUTED,
        ).pack(anchor="w", pady=(2, 10))
        row = tk.Frame(self.content, bg=PANEL)
        row.pack(fill="x", pady=(0, 8))
        for mode in ("Perch", "Roam", "Follow cursor"):
            self.button(row, mode, lambda value=mode: self.set_mode(value)).pack(
                side="left", padx=(0, 6)
            )
        row2 = tk.Frame(self.content, bg=PANEL)
        row2.pack(fill="x")
        for minutes in (5, 25):
            self.button(
                row2, f"Focus {minutes}m", lambda m=minutes: self.start_focus(m)
            ).pack(side="left", padx=(0, 6))
        self.button(row2, "Stop focus", self.stop_focus).pack(side="left")
        self.button(
            self.content,
            "Less motion" if not self.quiet else "Enable motion",
            self.toggle_motion,
        ).pack(anchor="w", pady=12)

    def set_mode(self, mode):
        self.mode = mode
        self.status.set(f"Pet mode: {mode}")

    def toggle_motion(self):
        self.quiet = not self.quiet
        self.status.set("Less motion enabled." if self.quiet else "Motion enabled.")
        if self.room == "Home":
            self.open_room("Home")

    def start_focus(self, minutes):
        self.focus.start(minutes)
        self.status.set(f"Focus • {minutes:02d}:00")

    def stop_focus(self):
        self.focus.stop()
        self.status.set("Focus stopped.")

    def room_guess(self):
        self.label(
            self.content,
            "A local game with 18 animals, creatures and objects.",
            fg=MUTED,
        ).pack(anchor="w")
        g = self.guess
        self.label(
            self.content,
            f"Question {len(g.asked) + 1} of up to 8" if g.question else "Result",
            fg=JADE,
        ).pack(anchor="w", pady=(16, 4))
        self.label(
            self.content,
            QUESTIONS[g.question] if g.question else g.outcome(),
            size=14,
            bold=True,
        ).pack(anchor="w", pady=(0, 10))
        row = tk.Frame(self.content, bg=PANEL)
        row.pack(anchor="w")
        if g.question:
            for caption, value in (("Yes", True), ("No", False), ("Not sure", None)):
                self.button(row, caption, lambda a=value: self.answer(a)).pack(
                    side="left", padx=(0, 8)
                )
        self.button(row, "New round", self.new_guess).pack(side="left")

    def answer(self, value):
        self.guess.answer(value)
        self.open_room("Guess")

    def new_guess(self):
        self.guess = Guess()
        self.open_room("Guess")

    def update_stroke(self, index):
        points, color = self.paths[index]
        if len(points) < 2:
            return
        coords = [axis for point in points for axis in point]
        if index in self.ink_items:
            self.paper.coords(self.ink_items[index], *coords)
        else:
            self.ink_items[index] = self.paper.create_line(
                *coords,
                fill=color,
                width=4,
                capstyle="round",
                joinstyle="round",
                tags="ink",
            )

    def redraw_sketch(self):
        self.paper.delete("ink")
        self.ink_items.clear()
        for index in range(len(self.paths)):
            self.update_stroke(index)

    def room_draw(self):
        self.label(
            self.content,
            "Drag to draw, or watch Blip doodle with his banana.",
            fg=MUTED,
        ).pack(anchor="w")
        self.paper = tk.Canvas(
            self.content,
            height=180,
            bg="#f2ead9",
            highlightthickness=1,
            highlightbackground="#cdbda5",
        )
        self.paper.pack(fill="both", expand=True, pady=8)
        self.paper.bind("<ButtonPress-1>", self.ink_start)
        self.paper.bind("<B1-Motion>", self.ink_move)
        self.paper.bind(
            "<ButtonRelease-1>", lambda e: setattr(self, "manual_stroke", None)
        )
        self.redraw_sketch()
        row = tk.Frame(self.content, bg=PANEL)
        row.pack(anchor="w")
        self.button(row, "Blip, draw!", self.draw_for_me).pack(side="left", padx=(0, 8))
        self.button(row, "Undo", self.undo_draw).pack(side="left", padx=(0, 8))
        self.button(row, "Clear", self.clear_draw).pack(side="left")

    def ink_start(self, event):
        if self.draw_phase or len(self.paths) >= 64:
            return
        self.manual_stroke = len(self.paths)
        self.paths.append(([(event.x, event.y)], "#916229"))

    def ink_move(self, event):
        if self.manual_stroke is not None:
            points, _ = self.paths[self.manual_stroke]
            point = (event.x, event.y)
            if len(points) < 500 and point != points[-1]:
                points.append(point)
                self.update_stroke(self.manual_stroke)

    def draw_for_me(self):
        if self.draw_phase or len(self.paths) >= 62:
            return
        self.manual_stroke = None
        self.draw_phase = 1
        self.draw_generation += 1
        self.draw_next(0, 0, self.draw_generation)

    def draw_next(self, path, index, generation):
        if self.closed or not self.draw_phase or generation != self.draw_generation:
            return
        if not index:
            self.paths.append(([], "#916229" if not path else LILAC))
        self.paths[-1][0].append(
            (DOODLES[path][index][0], DOODLES[path][index][1] - 30)
        )
        if self.room == "Draw" and self.detail is not None:
            self.update_stroke(len(self.paths) - 1)
        index += 1
        if index == len(DOODLES[path]):
            path, index = path + 1, 0
        if path == len(DOODLES):
            self.draw_phase = 0
            return
        self.root.after(
            10 if self.quiet else 48, self.draw_next, path, index, generation
        )

    def undo_draw(self):
        if not self.draw_phase and self.paths:
            self.manual_stroke = None
            item = self.ink_items.pop(len(self.paths) - 1, None)
            self.paths.pop()
            if item is not None:
                self.paper.delete(item)

    def clear_draw(self):
        self.draw_phase = 0
        self.draw_generation += 1
        self.paths.clear()
        self.manual_stroke = None
        self.redraw_sketch()

    def room_ask(self):
        self.label(
            self.content,
            "Search Wikipedia, or ask your local Ollama model.",
            fg=MUTED,
        ).pack(anchor="w", pady=(0, 5))
        self.query_entry = tk.Entry(
            self.content,
            textvariable=self.query,
            bg="#f2ead9",
            fg=INK,
            insertbackground=INK,
        )
        self.query_entry.pack(fill="x", ipady=4)
        row = tk.Frame(self.content, bg=PANEL)
        row.pack(fill="x", pady=8)
        self.request_buttons = []
        for label, kind in (
            ("Ask local", "local"),
            ("Search", "search"),
            ("Research", "research"),
        ):
            b = self.button(row, label, lambda action=kind: self.request(action))
            b.pack(side="left", padx=(0, 5))
            self.request_buttons.append(b)
        self.out = tk.Text(
            self.content,
            bg="#f2ead9",
            fg=INK,
            wrap="word",
            height=5,
            padx=8,
            pady=6,
            state="disabled",
        )
        self.out.pack(fill="both", expand=True)
        self.sources = tk.Frame(self.content, bg=PANEL)
        self.sources.pack(fill="x")
        self.show_response(
            *getattr(self, "last_response", ("Type a short question.", []))
        )
        self.set_busy(self.busy)

    def set_busy(self, busy):
        self.busy = busy
        if self.room == "Ask":
            for b in self.request_buttons:
                b.configure(state="disabled" if busy else "normal")

    def request(self, kind):
        if self.busy:
            return
        try:
            query = clean_query(self.query_entry.get())
            model = os.getenv("BLIP_LOCAL_MODEL", "").strip()
            if kind in ("local", "research") and not model:
                raise ValueError(
                    "Set BLIP_LOCAL_MODEL to an installed Ollama model and restart Blip. Search works without a model."
                )
        except ValueError as error:
            self.show_response(str(error), [])
            return
        self.set_busy(True)
        self.show_response("Working…", [])
        Thread(
            target=self.run_request,
            args=(kind, model, query),
            daemon=True,
            name="Blip request",
        ).start()

    def run_request(self, kind, model, query):
        results = []
        try:
            if kind in ("search", "research"):
                results = wiki_search(query)
            if kind == "local":
                answer = ask_local(model, query)
            elif not results:
                answer = "No Wikipedia matches. Try different words."
            elif kind == "search":
                answer = "\n\n".join(
                    f"[{i}] {title}\n{excerpt}"
                    for i, (title, excerpt, _) in enumerate(results, 1)
                )
            else:
                answer = ask_local(model, query, sources=results)
        except TimeoutError:
            answer = "The provider took too long. Try again."
        except ValueError as error:
            answer = f"Couldn't finish this request. {error}"
        except (
            OSError,
            HTTPException,
            AttributeError,
            KeyError,
            TypeError,
            RecursionError,
        ):
            answer = "Couldn't reach or read the provider. Check the connection or local Ollama setup."
        self.responses.put((answer, results))

    def show_response(self, text, results):
        self.last_response = (text, results)
        if self.room != "Ask" or self.detail is None:
            return
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        if results:
            text += "\n\nSOURCES\n" + "\n".join(
                f"[{i}] {url}" for i, (_, _, url) in enumerate(results, 1)
            )
        self.out.insert("1.0", text)
        self.out.configure(state="disabled")
        for old in self.sources.winfo_children():
            old.destroy()
        for i, (title, _, url) in enumerate(results, 1):
            self.button(
                self.sources, f"Copy link {i}", lambda link=url: self.copy_link(link)
            ).pack(side="left", padx=(0, 4), pady=3)
        self.fit_detail()

    def copy_link(self, link):
        self.root.clipboard_clear()
        self.root.clipboard_append(link)

    def place_pet(self, x, y):
        w, h = self.pet_size
        bounds = self.pet.winfo_screenwidth(), self.pet.winfo_screenheight()
        x = max(0, min(max(0, bounds[0] - w), int(x)))
        cloud_height = self.cloud_size[1] - 1
        floor = cloud_height if self.cloud_open and bounds[1] >= h + cloud_height else 0
        y = max(floor, min(max(0, bounds[1] - h), int(y)))
        if (x, y) != self.last_xy:
            self.last_xy = (x, y)
            self.pet.geometry(f"{w}x{h}+{x}+{y}")
            if self.cloud_open:
                self.place_cloud()

    def pet_press(self, e):
        self.drag = (e.x_root, e.y_root, *self.last_xy, False)

    def pet_move(self, e):
        if self.drag is None:
            return
        sx, sy, x, y, moved = self.drag
        dx, dy = e.x_root - sx, e.y_root - sy
        if moved or abs(dx) + abs(dy) > 5:
            self.drag = (sx, sy, x, y, True)
            self.mode = "Perch"
            self.place_pet(x + dx, y + dy)

    def pet_release(self, e):
        if self.drag and not self.drag[-1]:
            self.hide_cloud() if self.cloud_open else self.show_cloud()
        self.drag = None

    def pet_menu(self, e):
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()

    def tick(self):
        if self.closed:
            return
        for _ in range(10):
            try:
                tray_action = self.tray_events.get_nowait()
            except Empty:
                break
            if tray_action == "quit":
                self.quit()
                return
            if tray_action == "options":
                self.show_cloud()
            if tray_action == "tray_unavailable":
                self.status.set(
                    "Tray unavailable. Right-click Blip and choose Quit Blip."
                )
        if self.focus.poll():
            self.status.set("Focus complete. Take a stretch if you like.")
        left = self.focus.remaining()
        if left is not None:
            value = f"Focus • {left // 60:02}:{left % 60:02}"
            if self.status.get() != value:
                self.status.set(value)
        try:
            response = self.responses.get_nowait()
        except Empty:
            pass
        else:
            self.set_busy(False)
            self.show_response(*response)
        active = (
            not self.quiet
            and left is None
            and self.drag is None
            and not self.cloud_open
        )
        x, y = self.last_xy
        px, py = self.pet.winfo_pointerxy() if active else (x, y)
        target = px - self.pet_size[0] // 2 if active and abs(py - y) < 190 else None
        frame = self.motion.step(
            time.monotonic(),
            x,
            self.pet.winfo_screenwidth() - self.pet_size[0],
            self.mode if active else "Perch",
            target,
        )
        if self.drag is None:
            self.place_pet(frame.x, y)
        dx = px - frame.x - self.pet_size[0] // 2
        look = (
            (1 if dx > 9 else -1 if dx < -9 else 0)
            if active and abs(dx) < 170 and abs(py - y) < 180
            else 0
        )
        # Keep outline redraws lower than the movement tick. Positions still ease
        # every tick, but tiny scarf changes don't rebuild the native hit mask.
        phase = round(frame.phase * 3) / 3 if frame.speed > 0.03 else 0
        pose = (
            look,
            bool(self.draw_phase),
            phase,
            frame.direction,
            round(frame.speed, 1),
            round(frame.lean, 1),
            round(frame.scarf, 1),
            round(frame.bob, 1),
        )
        if getattr(self, "last_pose", None) != pose:
            self.pet_shape.reset()
            keeper(
                self.pet_shape,
                look=pose[0],
                drawing=pose[1],
                phase=pose[2],
                facing=pose[3],
                speed=pose[4],
                lean=pose[5],
                scarf=pose[6],
                bob=pose[7],
            )
            self.pet_shape.apply(self.pet)
            self.last_pose = pose
        self.root.after(36 if active and self.mode != "Perch" else 150, self.tick)

    def quit(self):
        if getattr(self, "closed", False):
            return
        self.closed = True
        if self.tray is not None:
            try:
                self.tray.visible = False
                self.tray.stop()
            except (RuntimeError, OSError):
                pass
        for shape in (
            getattr(self, "cloud_shape", None),
            getattr(self, "pet_shape", None),
        ):
            if shape is not None:
                shape.close()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description="Blip 2.0 desktop companion")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--reduced-motion", action="store_true")
    args = parser.parse_args()
    root = tk.Tk()
    App(root, args.reduced_motion)
    root.mainloop()


if __name__ == "__main__":
    main()
