# Blip 2.0 Alpha.6: The Cloud Room

The classic Blip Wukong returns with his gold circlet, red scarf, staff and blue cloud, plus a banana for drawing. Launching Blip shows only the mascot; click him to toggle a cloud of options above his head. Every tool stays inside that same cloud. No dashboard or separate tool window opens. Alpha.6 targets **Windows 10 and 11 (x64)**. It is a preview, not a replacement for the [stable Windows download](https://github.com/TahashiburRahman/blip/releases/latest).

![Blip on the desktop with the options cloud above his head](docs/blip-mascot.png)

*The Wukong mascot after clicking Blip. The options cloud stays closed on launch.*

![The Banana ink tool inside Blip’s cloud above Wukong](docs/blip-cloud-draw.png)

*Draw expands the same bubble; All tools returns to the compact menu.*

Gold stitching, a jade clasp, staff rings and cloud highlights retain the original Wukong silhouette. Blip accelerates and brakes instead of snapping direction; the scarf follows a fraction later. The banana stays visible and lifts when he draws.

[Download Alpha.6 for Windows x64](https://github.com/TahashiburRahman/blip/actions/runs/49461980944/artifacts/16843780293) · [Watch Blip roam](docs/blip-motion.gif) · [Design notes](docs/design.md)

| Room | Try it |
| --- | --- |
| **Focus** | Perch, roam, or follow the nearby cursor. Drag Blip to reposition him. Cloud Focus keeps him still for 5 or 25 minutes. |
| **Guess** | Think of an animal, creature, machine, or object from the 18-answer local deck. Blip asks up to 8 questions; **Not sure** is a valid response. |
| **Draw** | Drag to sketch, or choose **Blip, draw!** to see him doodle a cloud and star with his banana. Undo or clear works locally. |
| **Ask** | **Ask local** uses an installed Ollama model. **Search** lists linked Wikipedia snippets. **Research** combines those snippets with an Ollama answer. Source links can be copied without leaving the cloud. |

## Quick start

1. [Download the Alpha.6 Windows x64 ZIP](https://github.com/TahashiburRahman/blip/actions/runs/49461980944/artifacts/16843780293). It requires GitHub sign-in and expires December 22, 2026.
2. Extract the **entire** ZIP. Run `BlipNext.exe` from the extracted folder, with `_internal` beside it. No Python, installer, or Ollama is needed to try the mascot. The preview is unsigned; on a managed PC, follow your organization's software policy.
3. Confirm that only Wukong appears. Click him, choose **Draw**, go back with **‹ All tools**, then choose **Ask**. Both tools should stay in the same cloud. To exit completely, choose **Close Blip** from the Windows system tray.

[All alpha build runs](https://github.com/TahashiburRahman/blip/actions/workflows/alpha.yml?query=branch%3Aredesign%2Fblip-2)

Click Blip for his options, right-click for the context menu, or choose **Close Blip** in the Windows system tray. Use **‹ All tools** to return to the four choices, or **Close** / `Esc` to tuck the bubble away.

For source development with Python 3.10+ and Tk:

```powershell
python -m pip install .
python -m blip_next.app
```

Use `--reduced-motion` to launch without roaming.

### Optional local AI

Install [Ollama](https://docs.ollama.com/quickstart), start it locally, and install a model that fits your machine. Check its exact name using `ollama list`, then set `BLIP_LOCAL_MODEL` before starting Blip. No model is bundled or downloaded by Blip.

**Windows ZIP:** Open PowerShell in the extracted folder and launch the EXE from that same session:

```powershell
ollama list
$env:BLIP_LOCAL_MODEL = "your-installed-model"
.\BlipNext.exe
```

Replace `your-installed-model` with the exact name from `ollama list`. For a source checkout, replace the last line with `python -m blip_next.app`. To try **Search** without Ollama, open **Ask** and click **Search**.

**Search** and **Research** send the query to English Wikipedia only after you click the button. Local inference uses loopback, not a cloud API key; Ollama's own configuration is separate. Model answers can be wrong. Source buttons copy Wikipedia links. Nothing is searched in the background, and the app does not read other windows, messages, or files.

## Release checks

Alpha.6 keeps all tools inside the mascot’s cloud. It includes the Alpha.5 fixes for a stuck Ask panel after an interrupted provider response and heavy-sketch lag. Automated checks cover 100,000 simulated movement frames, the 32,000-point sketch limit, provider response limits, and Windows packaged startup/shutdown. The [Actions run](https://github.com/TahashiburRahman/blip/actions/runs/49461980944) shows the result for each build. Automated Windows runners do not replace hands-on Windows 10/11 testing.



```sh
python -m unittest -v
python -m blip_next.app --version
```

This alpha restores the Windows tray for opening options or closing Blip. It does not include the old Gmail or screen-capture integrations. Current movement is on the primary screen. Linux is used for automated cross-checks, not as a release target. The helper is available only in Blip, not as an observer inside other apps. Native installers and model quality/speed comparisons are separate work.

See [design notes](docs/design.md) for inspiration and verification boundaries.
