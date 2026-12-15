"""Windows system-tray adapter. Tk stays on the UI thread."""

from threading import Thread


def start_windows_tray(events):
    import pystray
    from PIL import Image, ImageDraw

    image = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(image)
    draw.ellipse((3, 3, 61, 61), fill="#1d2740")
    draw.arc((12, 11, 54, 50), 22, 161, fill="#ffca74", width=9)
    draw.arc((18, 8, 48, 39), 28, 156, fill="#ffd76b", width=5)
    draw.ellipse((14, 14, 19, 22), fill="#97dbc1")

    def queue(name):
        return lambda icon, item: events.put(name)

    tray = pystray.Icon(
        "blip-next",
        image,
        "Blip",
        pystray.Menu(
            pystray.MenuItem("Show options", queue("options"), default=True),
            pystray.MenuItem("Close Blip", queue("quit")),
        ),
    )

    def run():
        try:
            tray.run()
        except (OSError, RuntimeError):
            events.put("tray_unavailable")

    Thread(target=run, name="Blip tray", daemon=True).start()
    return tray
