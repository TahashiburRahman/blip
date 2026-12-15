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

    app.reveal_room("Draw")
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


def capture_cloud(app, destination):
    from PIL import Image, ImageGrab, ImageStat

    cloud, pet = app.cloud, app.pet
    left = min(cloud.winfo_rootx(), pet.winfo_rootx())
    top = cloud.winfo_rooty()
    right = max(
        cloud.winfo_rootx() + cloud.winfo_width(),
        pet.winfo_rootx() + pet.winfo_width(),
    )
    bottom = pet.winfo_rooty() + pet.winfo_height()
    with ImageGrab.grab(bbox=(left, top, right, bottom)) as image:
        assert max(ImageStat.Stat(image).stddev) > 10
        matte = Image.new("L", image.size)
        for top_level, painter in [(cloud, app.cloud_shape), (pet, app.pet_shape)]:
            matte.paste(
                painter.mask,
                (top_level.winfo_rootx() - left, top_level.winfo_rooty() - top),
                painter.mask,
            )
        clean = Image.new("RGB", image.size, "#182638")
        clean.paste(image.convert("RGB"), mask=matte)
        clean.save(destination)


def assert_in_cloud(root, app, cloud):
    assert cloud is app.cloud and cloud.winfo_ismapped() and app.pet.winfo_ismapped()
    assert root.state() == "withdrawn" and not root.winfo_ismapped()
    assert cloud.winfo_rooty() < app.pet.winfo_rooty()
    if app.detail is not None:
        assert app.detail.winfo_ismapped()
        assert app.detail.winfo_reqheight() <= app.detail.winfo_height(), (
            app.room,
            app.detail.winfo_reqheight(),
            app.detail.winfo_height(),
        )
    assert set(w for w in root.winfo_children() if isinstance(w, tk.Toplevel)) == {
        app.pet,
        cloud,
    }


def check_open_cloud_motion(root, app):
    app.quiet = False
    app.mode = "Roam"
    app.motion.direction = 1
    start_x = app.last_xy[0]
    cloud_xy = app.cloud.winfo_rootx(), app.cloud.winfo_rooty()
    end = time.monotonic() + 1.45
    while time.monotonic() < end:
        root.update()
        assert (app.cloud.winfo_rootx(), app.cloud.winfo_rooty()) == cloud_xy
        time.sleep(0.008)
    assert abs(app.last_xy[0] - start_x) >= 5, app.last_xy
    assert app.query_entry.get() == "Cloud"
    app.quiet = True
    print("PASS: Blip moves while Ask stays anchored and the typed query survives.")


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
        capture_cloud(app, Path(sys.argv[2]))
    for shown in (False, True):
        app.pet_canvas.event_generate("<ButtonPress-1>", x=78, y=65)
        app.pet_canvas.event_generate("<ButtonRelease-1>", x=78, y=65)
        root.update()
        assert bool(app.cloud.winfo_ismapped()) == shown and not root.winfo_ismapped()
    cloud = app.cloud
    app.cloud_actions["Draw"].invoke()
    root.update()
    assert app.room == "Draw"
    assert_in_cloud(root, app, cloud)
    assert app.cloud.winfo_width() > 244
    assert (
        abs(
            cloud.winfo_rootx()
            + app.outline_state[2]
            - (app.pet.winfo_rootx() + app.pet_size[0] // 2)
        )
        <= 4
    )
    app.back_to_cloud()
    root.update()
    assert_in_cloud(root, app, cloud)
    assert app.cloud.winfo_width() == round(304 * app.menu_scale())
    for button in app.cloud_actions.values():
        assert button.winfo_width() > 92 and button.winfo_height() > 29
        glyphs = [item for item in button.find_all() if button.type(item) == "text"]
        assert glyphs and button.itemcget(glyphs[-1], "fill") == "#27203a"
    app.cloud_actions["Guess"].invoke()
    root.update()
    assert_in_cloud(root, app, cloud)
    assert app.room == "Guess"
    card = "a dragon"
    while app.guess.question:
        app.answer(app.guess.question in CREATURES[card])
    assert app.guess.left == [card]

    app.back_to_cloud()
    app.cloud_actions["Draw"].invoke()
    root.update()
    assert_in_cloud(root, app, cloud)
    app.draw_for_me()
    end = time.monotonic() + 3
    while app.draw_phase and time.monotonic() < end:
        root.update()
        time.sleep(0.01)
    assert not app.draw_phase and len(app.paths) == 2
    assert len(app.paper.find_withtag("ink")) == 2
    from blip_next.cloud_ui import Pill

    buttons = [
        w
        for frame in app.content.winfo_children()
        for w in frame.winfo_children()
        if isinstance(w, Pill)
    ]
    assert len(buttons) == 4
    assert all(b.winfo_height() >= b.winfo_reqheight() for b in buttons), [
        (b.cget("text"), b.winfo_height(), b.winfo_reqheight()) for b in buttons
    ]
    if len(sys.argv) > 1:
        capture_cloud(app, Path(sys.argv[1]))

    stress_drawing(root, app)
    from types import SimpleNamespace

    line = [(x, 45) for x in range(20, 150, 13)]
    app.ink_start(SimpleNamespace(x=line[0][0], y=line[0][1]))
    app.ink_move(SimpleNamespace(x=line[-1][0], y=line[-1][1]))
    app.ink_end(None)
    deadline = time.monotonic() + 4
    while (app.remix_after or app.draw_phase) and time.monotonic() < deadline:
        root.update()
        time.sleep(0.008)
    assert "Wind trail" in app.remix_note.get()
    assert app.paths[0][0] == [line[0], line[-1]]
    assert len(app.paths) == 3
    app.undo_draw()
    assert len(app.paths) == 1
    app.back_to_cloud()
    app.cloud_actions["Focus"].invoke()
    root.update()
    assert_in_cloud(root, app, cloud)
    assert app.room == "Home"
    app.start_focus(5)
    assert app.focus.remaining() > 290
    app.stop_focus()
    assert app.focus.remaining() is None

    app.back_to_cloud()
    app.cloud_actions["Ask"].invoke()
    root.update()
    assert_in_cloud(root, app, cloud)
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
    assert "https://en.wikipedia.org/?curid=31" in app.out.get("1.0", "end")
    app.sources.winfo_children()[0].invoke()
    assert root.clipboard_get() == "https://en.wikipedia.org/?curid=31"
    assert all(button.cget("text") != "Open web" for button in app.request_buttons)
    app.back_to_cloud()
    app.cloud_actions["Ask"].invoke()
    root.update()
    assert app.query_entry.get() == "Cloud"
    check_open_cloud_motion(root, app)
    assert "Water droplets" in app.out.get("1.0", "end")
    assert_in_cloud(root, app, cloud)
    app.reveal_room("Lookup")
    app.guess_entry.insert(0, "off-deck clue")
    with patch(
        "blip_next.app.wiki_search",
        return_value=[
            (
                "Possible character",
                "Mocked clue match",
                "https://en.wikipedia.org/?curid=31",
            )
        ],
    ) as lookup:
        app.guess_button.invoke()
        deadline = time.monotonic() + 4
        while app.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(0.008)
        lookup.assert_called_once_with("off-deck clue")
    assert "Possible matches" in app.guess_out.get("1.0", "end")
    assert "Possible character" in app.guess_out.get("1.0", "end")
    assert_in_cloud(root, app, cloud)
    for _ in range(12):
        app.hide_cloud()
        root.update()
        assert not cloud.winfo_ismapped() and not root.winfo_ismapped()
        app.show_cloud()
        root.update()
        assert_in_cloud(root, app, cloud)
    print(
        "PASS: all tools stay inside the same shaped cloud, with Back, Close, and copyable sources."
    )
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
