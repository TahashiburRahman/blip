"""Opt-in Tk smoke on a disposable test display; no live providers."""

import sys
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from blip_next.app import App
from blip_next.engine import CREATURES


def record_turn(app, filename):
    from PIL import Image, ImageGrab

    app.root.withdraw()
    app.hide_cloud()
    app.quiet = False
    app.set_mode("Roam")
    screen = app.pet.winfo_screenwidth()
    y = app.last_xy[1]
    app.place_pet(screen - app.pet_size[0] - 68, y)
    region = (screen - 408, y - 8, screen, y + app.pet_size[1] + 8)
    frames, positions, directions = [], [], set()
    start = time.monotonic()
    for i in range(54):
        until = start + i / 13
        while time.monotonic() < until:
            app.root.update()
            time.sleep(0.004)
        app.root.update()
        x, top = app.pet.winfo_rootx(), app.pet.winfo_rooty()
        positions.append(x)
        directions.add(app.motion.direction)
        mask = Image.new("L", (region[2] - region[0], region[3] - region[1]))
        mask.paste(app.pet_shape.mask, (x - region[0], top - region[1]))
        clean = Image.new("RGB", mask.size, "#182638")
        with ImageGrab.grab(bbox=region) as screen_capture:
            clean.paste(screen_capture.convert("RGB"), mask=mask)
        frames.append(clean.quantize(colors=96))
    assert directions == {-1, 1}, directions
    assert max(positions) >= screen - app.pet_size[0] - 2
    assert positions[-1] < max(positions) - 18
    frames[0].save(
        filename,
        save_all=True,
        append_images=frames[1:],
        duration=77,
        loop=0,
        optimize=True,
    )
    print("PASS: real Tk mascot eased into the edge, turned and moved back.")


def stress_drawing(root, app):
    from types import SimpleNamespace

    app.open_room("Draw")
    root.update()
    app.clear_draw()
    elapsed_start = time.monotonic()
    for stroke in range(64):
        app.ink_start(SimpleNamespace(x=5, y=12))
        for point in range(1, 505):
            app.ink_move(SimpleNamespace(x=(5 + point) % 231, y=12 + stroke))
        app.manual_stroke = None
        root.update()
    elapsed = time.monotonic() - elapsed_start
    assert elapsed < 25, f"Drawing stress took {elapsed:.2f}s"
    assert len(app.paths) == 64 and all(len(points) == 500 for points, _ in app.paths)
    assert len(app.paper.find_withtag("ink")) == 64
    app.ink_start(SimpleNamespace(x=0, y=0))
    assert app.manual_stroke is None
    for _ in range(20):
        app.open_room("Home")
        app.open_room("Draw")
        root.update()
        assert len(app.paper.find_withtag("ink")) == 64
    app.undo_draw()
    assert len(app.paper.find_withtag("ink")) == 63
    app.clear_draw()
    assert not app.paths and not app.paper.find_withtag("ink")
    print(
        f"PASS: 64 strokes / 32,000 retained points in {elapsed:.2f}s; 20 room switches."
    )


def run():
    root = tk.Tk()
    root.geometry("520x490+200+35")
    app = App(root, quiet=True)
    root.geometry("520x490+200+35")
    errors = []
    root.report_callback_exception = lambda *args: errors.append(args)
    root.update()
    assert root.state() == "withdrawn" and not root.winfo_ismapped()
    assert app.pet.winfo_ismapped() and app.pet_canvas.find_withtag("keeper")
    assert not app.cloud.winfo_ismapped() and app.mode == "Roam"
    app.pet_canvas.event_generate("<ButtonPress-1>", x=78, y=65)
    app.pet_canvas.event_generate("<ButtonRelease-1>", x=78, y=65)
    root.update()
    assert (
        app.cloud.winfo_ismapped() and app.cloud.winfo_rooty() < app.pet.winfo_rooty()
    )
    if len(sys.argv) > 2:
        from PIL import ImageGrab, ImageStat

        left = min(app.cloud.winfo_rootx(), app.pet.winfo_rootx())
        top = app.cloud.winfo_rooty()
        right = max(
            app.cloud.winfo_rootx() + app.cloud.winfo_width(),
            app.pet.winfo_rootx() + app.pet.winfo_width(),
        )
        bottom = app.pet.winfo_rooty() + app.pet.winfo_height()
        with ImageGrab.grab(bbox=(left, top, right, bottom)) as pet:
            assert max(ImageStat.Stat(pet).stddev) > 10
            pet.save(Path(sys.argv[2]))
    for shown in (False, True):
        app.pet_canvas.event_generate("<ButtonPress-1>", x=78, y=65)
        app.pet_canvas.event_generate("<ButtonRelease-1>", x=78, y=65)
        root.update()
        assert bool(app.cloud.winfo_ismapped()) == shown and not root.winfo_ismapped()
    app.cloud_actions["Draw"].invoke()
    root.update()
    assert (
        root.winfo_ismapped()
        and app.pet.winfo_ismapped()
        and not app.cloud.winfo_ismapped()
    )
    assert app.room == "Draw"
    root.withdraw()
    root.update()
    assert not root.winfo_ismapped() and app.pet.winfo_ismapped()
    app.reveal()
    root.update()
    assert root.winfo_ismapped()

    app.open_room("Guess")
    card = "a dragon"
    while app.guess.question:
        app.answer(app.guess.question in CREATURES[card])
    assert app.guess.left == [card]

    app.open_room("Draw")
    root.update()
    app.draw_for_me()
    end = time.monotonic() + 3
    while app.draw_phase and time.monotonic() < end:
        root.update()
        time.sleep(0.01)
    assert not app.draw_phase and len(app.paths) == 2
    assert len(app.paper.find_withtag("ink")) == 2
    if len(sys.argv) > 1:
        from PIL import ImageGrab

        left, top = root.winfo_rootx(), root.winfo_rooty()
        with ImageGrab.grab(
            bbox=(left, top, left + root.winfo_width(), top + root.winfo_height())
        ) as im:
            im.save(Path(sys.argv[1]))

    stress_drawing(root, app)
    app.start_focus(5)
    assert app.focus.remaining() > 290
    app.stop_focus()
    assert app.focus.remaining() is None

    app.open_room("Ask")
    app.query_entry.insert(0, "Cloud")
    with patch(
        "blip_next.app.wiki_search",
        return_value=[
            ("Cloud", "Water droplets", "https://en.wikipedia.org/?curid=31")
        ],
    ):
        app.request("search")
        end = time.monotonic() + 3
        while app.busy and time.monotonic() < end:
            root.update()
            time.sleep(0.01)
    assert not app.busy and "Water droplets" in app.out.get("1.0", "end")
    if len(sys.argv) > 3:
        record_turn(app, Path(sys.argv[3]))
    assert not errors, errors
    app.tray_events.put("quit")
    app.tick()
    assert app.closed
    print(
        "PASS: mascot-first startup, cloud options above mascot, click to toggle cloud, explicit tools, guessing, banana drawing, focus, and opt-in search result rendering."
    )


if __name__ == "__main__":
    run()
