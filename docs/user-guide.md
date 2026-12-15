# Blip user guide

[← Back to the README](../readme.md)

**A little Monkey King for your desktop.** Blip rides a cloud along the edge of your screen, looks toward your cursor, and offers a joke, a kind word, or a quiet focus break. No account is required for the pet.

[Windows x64 v0.1.1](https://github.com/TahashiburRahman/blip/releases/download/v0.1.1/Blip-v0.1.1-windows-x86_64.zip) · [Latest release and other platforms](https://github.com/TahashiburRahman/blip/releases/latest) · [What's new](../CHANGELOG.md) · [Report a bug](https://github.com/TahashiburRahman/blip/issues)

![Blip, a tiny Sun Wukong sitting on a cloud](images/blip-preview.png)

## Get Blip running

| Platform | What to open | Support |
| --- | --- | --- |
| **Windows 10/11 x64** | Download the Windows ZIP from Releases, choose **Extract All**, open the extracted **Blip** folder, and run **Blip.exe**. Keep `_internal` next to it. | Primary target. |
| macOS | Extract the matching ZIP and open **Blip.app**. | Experimental. |
| Linux with X11 | Extract the matching archive and run `./Blip/Blip` from its extracted directory. The session needs a system tray. | Experimental; native Wayland is unsupported. |

Pick the platform download, not GitHub's **Source code** ZIP. The desktop bundle includes Python. It is not an installer and does not set Blip to start at login. Windows and macOS bundles aren't code-signed, and the macOS bundle isn't notarized. If your OS prompts, verify the download against the release's `SHA256SUMS` before deciding whether to run it.

## Use Blip

- **Click Blip** for a bounce, staff spin, and a little encouragement. Right-click Blip or use the tray icon for the full menu.
- **Cloud Focus** gives you a 5- or 25-minute focus session from either menu. Click Blip to check the time left, or choose **Stop focus** to end early. Blip stays still during a session without changing your **Pause motion** preference. If Blip is hidden when the timer ends, it stays hidden.
- **Pause motion** keeps Blip in place without turning off jokes or check-ins. To launch that way from a terminal, run `blip --reduced-motion` or `python main.py --reduced-motion`.
- **Check in on me** lets you choose one of three moods. Blip answers in a short speech bubble.
- **Show Blip** brings the companion back if you close or hide it. Choose **Quit** to exit completely. The transparent space around Blip is intended to let clicks reach your other apps.

### Cloud Focus in action

![Blip shows the time remaining in a Cloud Focus session](images/blip-cloud-focus.png)

*Captured from Blip v0.1.1 on a clean Linux test display.*

### Mood check-in

![Blip's check-in bubble with three mood buttons](images/blip-checkin.png)

## Optional features and privacy

**Screen snapshot.** Choose **Look at screen…** to take a snapshot only when you request one. Windows captures all monitors; macOS and Linux use the desktop exposed by their capture service. Close the preview or press Escape to discard the image. Only **Save PNG…** writes a file. Blip does not record the screen, upload snapshots, run OCR, or call an AI service. macOS may require Screen Recording permission for the app or the Terminal running it.

**Gmail.** Alerts are off at every launch. To opt in, open **Gmail settings…** and use a [Google app password](https://support.google.com/accounts/answer/185833), not your normal password. Blip uses TLS to check unread sender/subject headers in a read-only inbox; it doesn't download message bodies or mark messages read. The credential stays in memory for the session. Advanced users can supply `BLIP_GMAIL_ADDRESS` and `BLIP_GMAIL_APP_PASSWORD` through their local launch environment. Never paste a password into an issue, screenshot, or commit.

## Run from source

Install Python **3.10–3.14** with Tcl/Tk. On Debian/Ubuntu X11, install `python3-venv`, `python3-tk`, and the platform libraries in your package manager (`libx11-6 libxext6 libxrandr2`).

```sh
git clone https://github.com/TahashiburRahman/blip.git
cd blip
python -m venv .venv
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\blip.exe
```

**macOS / Linux**

```sh
.venv/bin/python -m pip install .
.venv/bin/blip
```

For troubleshooting, run `python main.py` with the virtual environment's Python. Logs rotate locally. Find them in `%LOCALAPPDATA%\Blip\blip.log` (Windows), `~/Library/Logs/Blip/blip.log` (macOS), or `$XDG_STATE_HOME/blip/blip.log` (Linux, default `~/.local/state/blip/blip.log`). Review logs before sharing them.

### Bring your own sprites

```sh
python main.py --sprites spritesheet.png --frame-width 128 --frame-height 128 --sprite-fps 8
```

Use a transparent PNG containing a grid of equal-sized frames, read left to right, top to bottom. A sheet can contain up to 256 frames. Custom art replaces the built-in rig; it still walks, mirrors, jumps, and displays messages.

## Develop, test, and build

```sh
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m unittest discover -v
python -m build
python -m twine check dist/*.whl dist/*.tar.gz
```

The default suite doesn't create a live desktop window, capture a real screen, or contact Gmail. On a test desktop, set `BLIP_GUI_TESTS=1` to opt in to the window/tray and capture checks. Target-platform bundles, checksums and the release process are covered in [Releasing Blip](releasing.md). A package build or version smoke check does not verify every desktop interaction.

[Contributing](../CONTRIBUTING.md) · [Security reporting](../SECURITY.md) · [MIT license](../LICENSE)
