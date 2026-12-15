"""Opt-in Tk smoke on a disposable test display; no live providers."""

import sys
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from blip_next.app import App
from blip_next.engine import CREATURES


def run():
    root = tk.Tk()
    root.geometry("520x490+200+35")
    app = App(root, quiet=True)
    root.geometry("520x490+200+35")
    errors = []
    root.report_callback_exception = lambda *args: errors.append(args)
    root.update()
    assert root.winfo_ismapped() and app.pet.winfo_ismapped()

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
    assert not errors, errors
    app.quit()
    print(
        "PASS: Tk startup, guessing, banana drawing, focus, and opt-in search result rendering."
    )


if __name__ == "__main__":
    run()
