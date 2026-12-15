"""Blip 2.0: small Tk companion with explicitly invoked tools."""

import argparse
import os
import sys
import tkinter as tk
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, SimpleQueue
from urllib.parse import urlencode

from .art import keeper
from .engine import QUESTIONS, Focus, Guess, ask_local, clean_query, wiki_search

VERSION = "2.0.0-alpha.1"
BG, PANEL, INK, MUTED = "#11172a", "#1d2740", "#fff4d9", "#b6c5dc"
GOLD, JADE, LILAC = "#ffca74", "#97dbc1", "#d5b9fc"
HINTS = {
    "Home": "Click the floating Blip to open the deck. Drag him to move; right-click for quick actions.",
    "Guess": "Think of an animal, creature, machine, or object. Choose Not sure when a question does not fit.",
    "Draw": "Drag with the banana, or let Blip draw a cloud for you. Drawings stay in this session.",
    "Ask": "Ask sends your prompt only to the local Ollama service. Search and Research send the query to Wikipedia.",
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
        self.focus = Focus()
        self.guess = Guess()
        self.room, self.mode = "Home", "Perch"
        self.quiet = quiet
        self.closed, self.busy = False, False
        self.drag, self.manual_stroke = None, None
        self.pet_size = (156, 144)
        self.last_xy, self.direction, self.draw_phase = None, 1, 0
        self.executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="blip-request"
        )
        self.responses = SimpleQueue()
        self.paths = []
        self.draw_generation = 0
        self.status = tk.StringVar(value="Ready")
        self.root.title("Blip • The Cloud Room")
        self.root.configure(bg=BG)
        self.root.geometry("520x490")
        self.root.minsize(450, 465)
        self.root.protocol("WM_DELETE_WINDOW", self.root.withdraw)

        header = tk.Frame(root, bg=BG, padx=20, pady=12)
        header.pack(fill="x")
        self.label(header, "B L I P    /    2 . 0", size=10, fg=GOLD, bold=True).pack(
            anchor="w"
        )
        self.label(header, "The Cloud Room", size=23, bold=True).pack(anchor="w")
        self.label(header, "", variable=self.status, fg=MUTED).pack(anchor="w")
        nav = tk.Frame(root, bg=BG, padx=16)
        nav.pack(fill="x")
        self.tabs = {}
        for room in HINTS:
            btn = self.button(nav, room, lambda name=room: self.open_room(name))
            btn.pack(side="left", fill="x", expand=True, padx=4)
            self.tabs[room] = btn
        self.content = tk.Frame(root, bg=PANEL, padx=16, pady=12)
        self.content.pack(fill="both", expand=True, padx=20, pady=(12, 8))
        footer = tk.Frame(root, bg=BG, padx=20)
        footer.pack(fill="x", pady=(0, 10))
        self.button(footer, "Need a hint?", self.show_hint).pack(side="left")
        self.button(footer, "Quit", self.quit).pack(side="right")

        self.pet = tk.Toplevel(root)
        self.pet.withdraw()
        self.pet.overrideredirect(True)
        self.pet.attributes("-topmost", True)
        pet_bg = "#030102" if sys.platform == "win32" else BG
        if sys.platform == "win32":
            try:
                self.pet.attributes("-transparentcolor", pet_bg)
            except tk.TclError:
                pet_bg = BG
        self.pet_canvas = tk.Canvas(
            self.pet, width=156, height=144, highlightthickness=0, bg=pet_bg
        )
        self.pet_canvas.pack()
        self.pet_canvas.bind("<ButtonPress-1>", self.pet_press)
        self.pet_canvas.bind("<B1-Motion>", self.pet_move)
        self.pet_canvas.bind("<ButtonRelease-1>", self.pet_release)
        self.pet_canvas.bind("<Button-3>", self.pet_menu)
        self.menu = tk.Menu(self.pet, tearoff=False)
        self.menu.add_command(label="Open Cloud Room", command=self.reveal)
        for mode in ("Perch", "Roam", "Follow cursor"):
            self.menu.add_command(
                label=mode, command=lambda value=mode: self.set_mode(value)
            )
        self.menu.add_separator()
        self.menu.add_command(
            label="Cloud Focus • 25m", command=lambda: self.start_focus(25)
        )
        self.menu.add_command(label="Quit Blip", command=self.quit)
        self.place_pet(30, self.pet.winfo_screenheight() - 220)
        self.pet.deiconify()
        self.open_room("Home")
        self.tick()

    def label(
        self, parent, text, *, size=10, fg=INK, bold=False, variable=None, wrap=420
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
            bg="#344362",
            fg=INK,
            activebackground=JADE,
            activeforeground=BG,
            relief="flat",
            padx=9,
            pady=5,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=parent.cget("bg"),
            highlightcolor=GOLD,
            takefocus=True,
        )

    def reveal(self):
        self.root.deiconify()
        self.root.lift()

    def show_hint(self):
        self.status.set(HINTS[self.room])

    def open_room(self, name):
        if not self.closed:
            self.room = name
            for room, tab in self.tabs.items():
                tab.configure(
                    bg=JADE if name == room else "#344362",
                    fg=BG if name == room else INK,
                )
            for child in self.content.winfo_children():
                child.destroy()
            self.label(self.content, name.upper(), size=11, fg=GOLD, bold=True).pack(
                anchor="w", pady=(0, 8)
            )
            getattr(self, "room_" + name.lower())()

    def room_home(self):
        self.label(
            self.content, "A quiet companion, not a pop-up.", size=15, bold=True
        ).pack(anchor="w")
        self.label(
            self.content,
            "Choose how Blip moves. Focus keeps him still without changing this choice.",
            fg=MUTED,
        ).pack(anchor="w", pady=(4, 12))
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
        self.label(self.content, "Guessing grove", size=15, bold=True).pack(anchor="w")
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

    def redraw_sketch(self):
        self.paper.delete("ink")
        for coords, color in self.paths:
            if len(coords) > 1:
                self.paper.create_line(
                    *[v for p in coords for v in p],
                    fill=color,
                    width=4,
                    capstyle="round",
                    joinstyle="round",
                    tags="ink",
                )

    def room_draw(self):
        self.label(self.content, "Banana ink", size=15, bold=True).pack(anchor="w")
        self.label(
            self.content,
            "Drag to draw, or watch Blip doodle with his banana.",
            fg=MUTED,
        ).pack(anchor="w")
        self.paper = tk.Canvas(
            self.content,
            height=180,
            bg="#101a2b",
            highlightthickness=1,
            highlightbackground="#415773",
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
        self.manual_stroke = [(event.x, event.y)]
        self.paths.append((self.manual_stroke, GOLD))

    def ink_move(self, event):
        if self.manual_stroke is not None and len(self.manual_stroke) < 500:
            self.manual_stroke.append((event.x, event.y))
            self.redraw_sketch()

    def draw_for_me(self):
        if self.draw_phase or len(self.paths) >= 62:
            return
        self.draw_phase = 1
        self.draw_generation += 1
        self.draw_next(0, 0, self.draw_generation)

    def draw_next(self, path, index, generation):
        if self.closed or not self.draw_phase or generation != self.draw_generation:
            return
        if not index:
            self.paths.append(([], GOLD if not path else LILAC))
        self.paths[-1][0].append(
            (DOODLES[path][index][0], DOODLES[path][index][1] - 30)
        )
        if self.room == "Draw":
            self.redraw_sketch()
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
            self.paths.pop()
            self.redraw_sketch()

    def clear_draw(self):
        self.draw_phase = 0
        self.draw_generation += 1
        self.paths.clear()
        self.manual_stroke = None
        self.redraw_sketch()

    def room_ask(self):
        self.label(
            self.content, "Ask locally, or look things up", size=14, bold=True
        ).pack(anchor="w")
        self.label(
            self.content,
            "Search uses Wikipedia. Research sends your query there, then uses an installed Ollama model.",
            fg=MUTED,
        ).pack(anchor="w", pady=(3, 7))
        self.query_entry = tk.Entry(
            self.content, bg="#101a2b", fg=INK, insertbackground=INK
        )
        self.query_entry.pack(fill="x", ipady=4)
        row = tk.Frame(self.content, bg=PANEL)
        row.pack(fill="x", pady=8)
        self.request_buttons = []
        for label, kind in (
            ("Ask local", "local"),
            ("Search", "search"),
            ("Research", "research"),
            ("Open web", "browser"),
        ):
            b = self.button(row, label, lambda action=kind: self.request(action))
            b.pack(side="left", padx=(0, 5))
            self.request_buttons.append(b)
        self.out = tk.Text(
            self.content,
            bg="#101a2b",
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
        if kind == "browser":
            webbrowser.open("https://duckduckgo.com/?" + urlencode({"q": query}))
            return
        self.set_busy(True)
        self.show_response("Working…", [])
        self.executor.submit(self.run_request, kind, model, query)

    def run_request(self, kind, model, query):
        results = []
        try:
            if kind in ("search", "research"):
                results = wiki_search(query)
            if kind == "local":
                answer = ask_local(model, query)
            elif not results:
                answer = "No Wikipedia matches. Try different words or Open web."
            elif kind == "search":
                answer = "\n\n".join(
                    f"[{i}] {title}\n{excerpt}"
                    for i, (title, excerpt, _) in enumerate(results, 1)
                )
            else:
                answer = ask_local(model, query, sources=results)
        except ValueError as error:
            answer = f"Couldn't finish this request. {error}"
        except (OSError, AttributeError, KeyError, TypeError):
            answer = "Couldn't reach or read the provider. Check the connection or local Ollama setup."
        self.responses.put((answer, results))

    def show_response(self, text, results):
        self.last_response = (text, results)
        if self.room != "Ask":
            return
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.insert("1.0", text)
        self.out.configure(state="disabled")
        for old in self.sources.winfo_children():
            old.destroy()
        for i, (title, _, url) in enumerate(results, 1):
            self.button(
                self.sources, f"Source {i}", lambda link=url: webbrowser.open(link)
            ).pack(side="left", padx=(0, 5), pady=3)

    def place_pet(self, x, y):
        w, h = self.pet_size
        bounds = self.pet.winfo_screenwidth(), self.pet.winfo_screenheight()
        x = max(0, min(max(0, bounds[0] - w), int(x)))
        y = max(0, min(max(0, bounds[1] - h), int(y)))
        if (x, y) != self.last_xy:
            self.last_xy = (x, y)
            self.pet.geometry(f"{w}x{h}+{x}+{y}")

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
            self.reveal()
        self.drag = None

    def pet_menu(self, e):
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()

    def tick(self):
        if self.closed:
            return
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
        active = not self.quiet and left is None and self.drag is None
        if active and self.mode != "Perch":
            x, y = self.last_xy
            if self.mode == "Roam":
                if x <= 0 or x >= max(0, self.pet.winfo_screenwidth() - 156):
                    self.direction = 1 if x <= 0 else -1
                self.place_pet(x + 4 * self.direction, y)
            elif self.mode == "Follow cursor":
                px, py = self.pet.winfo_pointerxy()
                delta = px - x - 78
                if abs(delta) > 30 and abs(py - y) < 190:
                    self.place_pet(x + max(-7, min(7, delta)), y)
        px, py = self.pet.winfo_pointerxy() if active else self.last_xy
        x, y = self.last_xy
        dx = px - x - 78
        look = (
            (1 if dx > 9 else -1 if dx < -9 else 0)
            if active and abs(dx) < 170 and abs(py - y) < 180
            else 0
        )
        pose = (look, bool(self.draw_phase))
        if getattr(self, "last_pose", None) != pose:
            self.pet_canvas.delete("keeper")
            keeper(self.pet_canvas, look=look, drawing=pose[1])
            self.last_pose = pose
        self.root.after(110 if active else 180, self.tick)

    def quit(self):
        self.closed = True
        self.executor.shutdown(wait=False, cancel_futures=True)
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
