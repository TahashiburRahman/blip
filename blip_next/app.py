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
from .cloud_ui import FONT, INK, MUTED, PAPER, Pill, SoftField, style_sketch
from .engine import (
    CREATURES,
    MAX_QUESTIONS,
    QUESTIONS,
    Focus,
    Guess,
    ask_local,
    clean_query,
    wiki_search,
)
from .motion import Motion
from .native import ShapeAdapter, windows_instance
from .sketch import MANUAL_INK, REMIX_INK, embellish
from .tray import start_windows_tray

VERSION = "2.0.2"
BG = PANEL = PAPER
GOLD, JADE, LILAC = "#85592a", "#375d54", "#72499e"
MENU_SIZE = (304, 186)
ROOM_HEIGHTS = {"Home": 320, "Guess": 300, "Draw": 392, "Ask": 390, "Lookup": 390}
ROOM_TITLES = {
    "Home": "Cloud Focus",
    "Guess": "Guess",
    "Draw": "Banana ink",
    "Ask": "Ask",
    "Lookup": "Find a match",
}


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
        self.remix_round = 0
        self.remix_after = None
        self.auto_remix = True
        self.remix_batch = None
        self.remix_note = tk.StringVar(value="Draw a shape. Blip will add a flourish.")
        self.status = tk.StringVar(value="Ready")
        self.query = tk.StringVar()
        self.guess_clue = tk.StringVar()
        self.guess_response = ("Try a power, costume, or story title.", [])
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
        self.cloud_anchor = None
        self.make_cloud(pet_bg)
        self.place_pet(30, self.pet.winfo_screenheight() - 220)
        keeper(self.pet_shape)
        self.pet_shape.apply(self.pet)
        self.pet.deiconify()
        if sys.platform == "win32":
            self.tray = start_windows_tray(self.tray_events)
        self.tick()

    def label(
        self, parent, text, *, size=11, fg=INK, bold=False, variable=None, wrap=350
    ):
        return tk.Label(
            parent,
            text=text,
            textvariable=variable,
            fg=fg,
            bg=parent.cget("bg"),
            font=(FONT, size, "bold" if bold else "normal"),
            wraplength=wrap,
            justify="left",
            anchor="w",
        )

    def button(self, parent, text, callback, *, primary=False):
        return Pill(parent, text, callback, primary=primary)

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
            cloud,
            width=MENU_SIZE[0],
            height=MENU_SIZE[1],
            bg=transparent_bg,
            highlightthickness=0,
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
        pts = rounded_contour(outline, 3)
        shape = self.cloud_shape
        shape.canvas.delete("cloud-rim")
        shape.mask.paste(0, (0, 0, *shape.mask.size))
        for dy, color in ((4, "#9590ca"), (2, "#e6cbf4"), (0, BG)):
            shape.create_polygon(
                *[v for x, y in pts for v in (x, y + dy)],
                fill=color,
                tags="cloud-rim",
            )
        shape.canvas.tag_lower("cloud-rim")

    def reset_cloud_surface(self, size):
        for child in self.cloud_surface.winfo_children():
            child.destroy()
        self.cloud_actions = {}
        self.detail = None
        self.cloud_size = size
        self.cloud_anchor = None
        self.cloud_patrol = None
        self.outline_state = None
        self.cloud_surface.configure(width=size[0], height=size[1])
        self.cloud_shape.reset(size)

    def menu_scale(self):
        return min(1.5, max(1.0, float(self.cloud.tk.call("tk", "scaling")) / (4 / 3)))

    def paint_menu(self):
        scale = self.menu_scale()
        w, h = (round(v * scale) for v in MENU_SIZE)
        self.reset_cloud_surface((w, h))
        surface = self.cloud_surface
        surface.create_text(
            w / 2,
            42 * scale,
            text="✦  Blip’s cloud  ✦",
            fill=INK,
            font=(FONT, 13, "bold"),
        )
        actions = (
            ("Ask", "Ask"),
            ("Guess", "Guess"),
            ("Draw", "Draw"),
            ("Focus", "Home"),
        )
        for index, (label, room) in enumerate(actions):
            btn = self.button(
                surface,
                label,
                lambda name=room: self.reveal_room(name),
                primary=label == "Ask",
            )
            surface.create_window(
                (89 + (index % 2) * 125) * scale,
                (82 + (index // 2) * 42) * scale,
                width=int(112 * scale),
                height=int(35 * scale),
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
        if self.cloud_anchor is None:
            self.cloud_anchor = max(
                0, min(max(0, screen - width), x + (self.pet_size[0] - width) // 2)
            )
        left = min(self.cloud_anchor, max(0, screen - width))
        self.cloud_anchor = left
        tail = max(54, min(width - 54, x + self.pet_size[0] // 2 - left))
        # Move the tail in small steps while keeping the controls stationary.
        state = width, height, (tail // 4) * 4
        if state != self.outline_state:
            self.paint_cloud_outline(*state)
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
        elif name == "Lookup":
            self.guess_entry.focus_force()
        else:
            self.cloud.focus_set()

    def paint_detail(self, name):
        # A tool page grows the same silhouette, never a second Toplevel.
        width = min(round(470 * self.menu_scale()), self.pet.winfo_screenwidth())
        height = ROOM_HEIGHTS[name]
        self.reset_cloud_surface((width, height))
        self.detail = tk.Frame(self.cloud_surface, bg=BG)
        self.detail.place(x=37, y=65, width=width - 74, height=height - 129)
        header = tk.Frame(self.detail, bg=BG)
        header.pack(fill="x", pady=(0, 13))
        self.button(header, "‹ All tools", self.back_to_cloud).pack(side="left")
        self.label(header, ROOM_TITLES[name], size=15, bold=True).pack(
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
        if self.cloud_shape.mask.size != (width, height):
            self.cloud_shape.reset((width, height))
        self.detail.place_configure(height=height - 129)
        self.refresh_cloud()

    def paint_cloud_outline(self, width, height, tail):
        # A rounded nimbus with distinct crown lobes, shoulder lobes, and tail.
        bottom = height - (25 if self.detail is None else 41)
        upper = 1.0 if self.detail is None else 1.3
        outline = [
            (x * width, y * upper)
            for x, y in (
                (0.031, 59),
                (0.072, 47),
                (0.10, 30),
                (0.158, 19),
                (0.231, 23),
                (0.264, 12),
                (0.334, 5),
                (0.415, 9),
                (0.451, 22),
                (0.491, 12),
                (0.559, 4),
                (0.641, 8),
                (0.694, 24),
                (0.755, 17),
                (0.823, 19),
                (0.895, 33),
                (0.919, 45),
                (0.969, 55),
                (0.988, 75),
            )
        ]
        outline += [
            (width - 4, bottom * 0.46),
            (width - 16, bottom * 0.62),
            (width - 4, bottom * 0.75),
            (width - 5, bottom - 27),
            (width - 16, bottom - 13),
            (width - 35, bottom - 3),
            (width - 56, bottom - 1),
            (tail + 17, bottom),
            (tail + 3, height - 7),
            (tail - 13, bottom),
            (47, bottom),
            (29, bottom - 4),
            (13, bottom - 13),
            (5, bottom - 30),
            (5, bottom * 0.75),
            (17, bottom * 0.59),
            (5, bottom * 0.46),
            (4, 79),
        ]
        if self.detail is None:
            side_y = {bottom * fraction for fraction in (0.46, 0.59, 0.62, 0.75)}
            outline = [point for point in outline if point[1] not in side_y]
        self.paint_outline(outline)

    def fit_detail(self):
        self.cloud.update_idletasks()
        height = max(ROOM_HEIGHTS[self.room], self.detail.winfo_reqheight() + 136)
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
            f"Think of a character, animal or object. {len(CREATURES)} possibilities, all offline.",
            fg=MUTED,
        ).pack(anchor="w")
        g = self.guess
        self.label(
            self.content,
            f"Question {len(g.asked) + 1} of up to {MAX_QUESTIONS}"
            if g.question
            else "Result",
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
        next_row = tk.Frame(self.content, bg=PANEL)
        next_row.pack(anchor="w", pady=(4, 0))
        if g.history:
            self.button(next_row, "Undo answer", self.undo_guess).pack(
                side="left", padx=(0, 5)
            )
        self.button(next_row, "New round", self.new_guess).pack(
            side="left", padx=(0, 5)
        )
        if not g.question:
            self.button(
                next_row,
                "Find online",
                lambda: self.reveal_room("Lookup"),
                primary=True,
            ).pack(side="left")

    def undo_guess(self):
        self.guess.undo()
        self.open_room("Guess")

    def room_lookup(self):
        self.label(
            self.content,
            "Optional: send a clue to Wikipedia for possible matches.",
            fg=MUTED,
        ).pack(anchor="w", pady=(0, 5))
        field = SoftField(
            self.content,
            tk.Entry,
            height=42,
            textvariable=self.guess_clue,
            insertbackground=INK,
        )
        field.pack(fill="x")
        self.guess_entry = field.editor
        row = tk.Frame(self.content, bg=PANEL)
        row.pack(fill="x", pady=7)
        self.guess_button = self.button(
            row, "Search Wikipedia", self.request_guess_lookup, primary=True
        )
        self.guess_button.pack(side="left", padx=(0, 5))
        self.button(row, "Back to Guess", lambda: self.open_room("Guess")).pack(
            side="left"
        )
        reply = SoftField(
            self.content, tk.Text, height=126, wrap="word", state="disabled"
        )
        reply.pack(fill="both", expand=True)
        self.guess_out = reply.editor
        self.show_guess_response(*self.guess_response)
        self.guess_button.configure(state="disabled" if self.busy else "normal")

    def request_guess_lookup(self):
        if self.busy:
            return
        try:
            clue = clean_query(self.guess_entry.get())
        except ValueError as error:
            self.show_guess_response(str(error), [])
            return
        self.set_busy(True)
        self.show_guess_response("Looking up your clue…", [])
        Thread(
            target=self.run_request,
            args=("search", "", clue, "Lookup"),
            name="Blip Guess lookup",
            daemon=True,
        ).start()

    def show_guess_response(self, text, results):
        self.guess_response = (text, results)
        if self.room != "Lookup" or self.detail is None:
            return
        if results:
            text = "Possible matches, not confirmed guesses.\n\n" + "\n\n".join(
                f"{title}\n{excerpt}\n{url}" for title, excerpt, url in results
            )
        self.guess_out.configure(state="normal")
        self.guess_out.replace("1.0", "end", text)
        self.guess_out.configure(state="disabled")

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
        self.label(self.content, "", variable=self.remix_note, fg=MUTED).pack(
            anchor="w"
        )
        self.paper = tk.Canvas(
            self.content,
            height=180,
            bg=BG,
            highlightthickness=0,
        )
        style_sketch(self.paper)
        self.paper.pack(fill="both", expand=True, pady=8)
        self.paper.bind("<ButtonPress-1>", self.ink_start)
        self.paper.bind("<B1-Motion>", self.ink_move)
        self.paper.bind("<ButtonRelease-1>", self.ink_end)
        self.redraw_sketch()
        row = tk.Frame(self.content, bg=PANEL)
        row.pack(anchor="w")
        self.button(row, "Remix", self.draw_for_me, primary=True).pack(
            side="left", padx=(0, 5)
        )
        self.button(row, "Undo", self.undo_draw).pack(side="left", padx=(0, 8))
        self.button(row, "Clear", self.clear_draw).pack(side="left", padx=(0, 5))
        self.auto_button = self.button(
            row, "Auto on" if self.auto_remix else "Auto off", self.toggle_auto_remix
        )
        self.auto_button.pack(side="left")

    def toggle_auto_remix(self):
        self.auto_remix = not self.auto_remix
        self.auto_button.title = "Auto on" if self.auto_remix else "Auto off"
        self.auto_button.paint()
        self.cancel_remix()

    def cancel_remix(self):
        if self.remix_after is not None:
            self.root.after_cancel(self.remix_after)
            self.remix_after = None

    def ink_end(self, _event):
        had_ink = (
            self.manual_stroke is not None
            and len(self.paths[self.manual_stroke][0]) > 1
        )
        self.manual_stroke = None
        if had_ink and self.auto_remix:
            self.cancel_remix()
            self.remix_after = self.root.after(1250, self.remix_idle)

    def remix_idle(self):
        self.remix_after = None
        if self.cloud_open and self.room == "Draw" and self.manual_stroke is None:
            self.draw_for_me()

    def ink_start(self, event):
        self.cancel_remix()
        if self.draw_phase:
            self.draw_generation += 1
            self.draw_phase = 0
            self.undo_draw()
        if len(self.paths) >= 64:
            return
        self.manual_stroke = len(self.paths)
        self.remix_batch = None
        self.paths.append(([(event.x, event.y)], MANUAL_INK))

    def ink_move(self, event):
        if self.manual_stroke is not None:
            points, _ = self.paths[self.manual_stroke]
            point = (event.x, event.y)
            if len(points) < 500 and point != points[-1]:
                points.append(point)
                self.update_stroke(self.manual_stroke)

    def draw_for_me(self):
        self.cancel_remix()
        if self.draw_phase or len(self.paths) >= 62:
            return
        self.manual_stroke = None
        source = [points for points, color in self.paths if color == MANUAL_INK]
        title, self.remix_paths = embellish(
            source,
            self.paper.winfo_width(),
            self.paper.winfo_height(),
            self.remix_round,
        )
        self.remix_note.set(f"Blip added: {title}. Your ink stays as drawn.")
        self.fit_detail()
        self.remix_round += 1
        self.remix_batch = len(self.paths)
        self.draw_phase = 1
        self.draw_generation += 1
        self.draw_next(0, 0, self.draw_generation)

    def draw_next(self, path, index, generation):
        if self.closed or not self.draw_phase or generation != self.draw_generation:
            return
        if not index:
            self.paths.append(
                ([], REMIX_INK[(path + self.remix_round) % len(REMIX_INK)])
            )
        self.paths[-1][0].append(self.remix_paths[path][index])
        if self.room == "Draw" and self.detail is not None:
            self.update_stroke(len(self.paths) - 1)
        index += 1
        if index == len(self.remix_paths[path]):
            path, index = path + 1, 0
        if path == len(self.remix_paths):
            self.draw_phase = 0
            return
        self.root.after(
            10 if self.quiet else 24, self.draw_next, path, index, generation
        )

    def undo_draw(self):
        self.cancel_remix()
        if not self.draw_phase and self.paths:
            self.manual_stroke = None
            end = len(self.paths) - 1 if self.remix_batch is None else self.remix_batch
            while len(self.paths) > end:
                item = self.ink_items.pop(len(self.paths) - 1, None)
                self.paths.pop()
                if item is not None:
                    self.paper.delete(item)
            self.remix_batch = None

    def clear_draw(self):
        self.cancel_remix()
        self.draw_phase = 0
        self.draw_generation += 1
        self.paths.clear()
        self.remix_batch = None
        self.manual_stroke = None
        self.remix_note.set("Draw a shape. Blip will add a flourish.")
        self.fit_detail()
        self.redraw_sketch()

    def room_ask(self):
        self.label(
            self.content,
            "Search Wikipedia, or ask your local Ollama model.",
            fg=MUTED,
        ).pack(anchor="w", pady=(0, 5))
        query_field = SoftField(
            self.content,
            tk.Entry,
            height=40,
            textvariable=self.query,
            insertbackground=INK,
        )
        query_field.pack(fill="x")
        self.query_entry = query_field.editor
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
        answer_field = SoftField(
            self.content, tk.Text, height=126, wrap="word", state="disabled"
        )
        answer_field.pack(fill="both", expand=True)
        self.out = answer_field.editor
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
        elif self.room == "Lookup":
            self.guess_button.configure(state="disabled" if busy else "normal")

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

    def run_request(self, kind, model, query, destination=None):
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
        self.responses.put(
            (answer, results, destination) if destination else (answer, results)
        )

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
            ).grid(
                row=(i - 1) // 2, column=(i - 1) % 2, sticky="w", padx=(0, 5), pady=2
            )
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
            self.cloud_anchor = self.cloud_patrol = None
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
            if len(response) == 3 and response[2] == "Lookup":
                self.show_guess_response(*response[:2])
            else:
                self.show_response(*response)
        active = not self.quiet and left is None and self.drag is None
        x, y = self.last_xy
        px, py = self.pet.winfo_pointerxy() if active else (x, y)
        target = px - self.pet_size[0] // 2 if active and abs(py - y) < 190 else None
        maximum = max(0, self.pet.winfo_screenwidth() - self.pet_size[0])
        origin, edge = 0, maximum
        mode = self.mode if active else "Perch"
        pacing = 1.0
        if (
            self.cloud_open
            and self.cloud_anchor is not None
            and active
            and mode != "Perch"
        ):
            width = self.cloud_size[0]
            center = self.cloud_anchor + width // 2 - self.pet_size[0] // 2
            if self.cloud_patrol is None:
                self.cloud_patrol = (
                    min(x, max(0, center - 70)),
                    max(x, min(maximum, center + 70)),
                )
            lo, hi = self.cloud_patrol
            origin, edge = min(lo, maximum), min(hi, maximum)
            mode, target, pacing = "Roam", None, 0.40
        frame = self.motion.step(
            time.monotonic(),
            x - origin,
            edge - origin,
            mode,
            target,
            pacing=pacing,
        )
        px_pet = frame.x + origin
        if self.drag is None:
            self.place_pet(px_pet, y)
        dx = px - px_pet - self.pet_size[0] // 2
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
    # Keep the mutex handle alive as long as Tk owns the mascot and tray.
    with windows_instance() as acquired:
        if acquired:
            root = tk.Tk()
            App(root, args.reduced_motion)
            root.mainloop()


if __name__ == "__main__":
    main()
