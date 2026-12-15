# Blip 2.0 Alpha: The Cloud Room

The classic Blip Wukong returns with his gold circlet, red scarf, staff and blue cloud, plus a banana for drawing. Launching Blip shows only the mascot; click him to toggle a cloud of options above his head. No dashboard opens on startup. This is a rewrite for early testing, not a replacement for the [stable Windows download](https://github.com/TahashiburRahman/blip/releases/latest).

![Blip on the desktop with the options cloud above his head](docs/blip-mascot.png)

*The polished Alpha.4 mascot after clicking Blip. The options cloud stays closed on launch.*

![Blip eases to the edge and turns back, with a delayed scarf swing](docs/blip-motion.gif)

Gold stitching, a jade clasp, staff rings and cloud highlights retain the original Wukong silhouette. Blip accelerates and brakes instead of snapping direction; the scarf follows a fraction later. The banana stays visible and lifts when he draws.

[Windows alpha build artifacts](https://github.com/TahashiburRahman/blip/actions/workflows/alpha.yml?query=branch%3Aredesign%2Fblip-2) · [See the optional drawing room](docs/blip-next-preview.png)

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

On Windows you can use the **Windows alpha build artifact** linked above. Extract the entire ZIP, run `BlipNext.exe`, and leave `_internal` beside it. To run from source on any supported test platform, run `python -m pip install .` first, then use the command above. To launch still, append `--reduced-motion`. Click Blip for the head bubble, or right-click for the context menu. On Windows, choose **Close Blip** in the system tray to exit. An optional tool window opens only after you choose a tool.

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

This alpha restores the Windows tray for opening options or closing Blip. It does not include the old Gmail or screen-capture integrations. Current movement is on the primary screen. The helper is available only in Blip, not as an observer inside other apps. Native installers and model quality/speed comparisons are separate work.

See [design notes](docs/design.md) for inspiration and verification boundaries.
