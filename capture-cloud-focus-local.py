import os
from types import SimpleNamespace
from unittest.mock import patch
from PIL import ImageGrab, ImageStat
import main

root = main.create_root()
with patch.object(main.Blip, "_start_tray", lambda self: setattr(self, "tray", SimpleNamespace())):
    app = main.Blip(root, main.parse_args([]))
root.update()
try:
    app.cloud_focus(25)
    root.update()
    app.canvas.event_generate("<Button-1>", x=main.WIDTH // 2, y=round(app.head_y))
    root.update()
    assert app.bubble.startswith("Cloud Focus: ") and app.bubble.endswith(" left."), app.bubble
    assert app.motion_still and root.winfo_ismapped()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    bbox = (max(0, x - 22), max(0, y - 16), min(root.winfo_screenwidth(), x + main.WIDTH + 22),
            min(root.winfo_screenheight(), y + main.HEIGHT + 8))
    with ImageGrab.grab(bbox=bbox, xdisplay=os.environ["DISPLAY"]) as img:
        assert all(v > 10 for v in ImageStat.Stat(img).stddev)
        img.convert("RGB").save("docs/images/blip-cloud-focus.png", optimize=True)
    print(app.bubble, bbox)
finally:
    app.quit()
