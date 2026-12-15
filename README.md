# Blip 2.0 Alpha: The Cloud Room

A small desktop companion with a banana in his hand. This is a rewrite for early testing, not a replacement for the [stable Windows download](https://github.com/TahashiburRahman/blip/releases/latest).

![Blip 2.0 Draw room showing a cloud and star made with Banana Ink](docs/blip-next-preview.png)

*Actual Blip 2.0 Alpha capture from the Linux GUI test.*

| Room | Try it |
| --- | --- |
| **Home** | Perch, roam, or follow the nearby cursor. Drag Blip to reposition him. Cloud Focus keeps him still for 5 or 25 minutes. |
| **Guess** | Think of an animal, creature, machine, or object from the 18-answer local deck. Blip asks up to 8 questions; **Not sure** is a valid response. |
| **Draw** | Drag to sketch, or choose **Blip, draw!** to see him doodle a cloud and star with his banana. Undo or clear works locally. |
| **Ask** | **Ask local** uses an installed Ollama model. **Search** lists linked Wikipedia snippets. **Research** combines those snippets with an Ollama answer. **Open web** starts a broader search in your browser. |

## Quick start

Use Python 3.10 or later with Tcl/Tk available. Windows and macOS use a Python distribution that includes Tk; on Debian/Ubuntu install `python3-tk`. In this checkout:

```sh
python -m blip_next.app
```

The pet and local rooms add no Python package dependencies. To start still, append `--reduced-motion`. Click the pet to reopen the Cloud Room; choose **Quit** to shut both windows.

### Optional local AI

Install [Ollama](https://docs.ollama.com/quickstart), start it locally, and install a model that fits your machine. Check its exact name using `ollama list`, then set `BLIP_LOCAL_MODEL` before starting Blip. No model is bundled or downloaded by Blip.

**PowerShell**
```powershell
$env:BLIP_LOCAL_MODEL = "your-installed-model"
python -m blip_next.app
```

**macOS / Linux**
```sh
BLIP_LOCAL_MODEL=your-installed-model python -m blip_next.app
```

**Search** and **Research** send the query to English Wikipedia only after you click the button. **Open web** sends the query to DuckDuckGo in your browser. Local inference uses loopback, not a cloud API key; Ollama's own configuration is separate. Model answers can be wrong. Source buttons open the corresponding Wikipedia pages. Nothing is searched in the background, and the app does not read other windows, messages, or files.

## Test

```sh
python -m unittest -v
python -m blip_next.app --version
```

This alpha does not include the old system-tray, Gmail, or screen-capture integrations. Current movement is on the primary screen. The helper is available only in Blip, not as an observer inside other apps. Native installers and model quality/speed comparisons are separate work.

See [design notes](docs/design.md) for inspiration and verification boundaries.
