# Blip 2.0 Remastered

Wukong roams your desktop with a banana. His tools live in one cloud bubble, not a separate window.

**[↓ Download Blip 2.0 Remastered for Windows 10/11 x64](https://github.com/TahashiburRahman/blip/releases/download/v2.0.2/Blip-2.0.2-Remastered-Windows-x64.zip)**

Free, unsigned Windows build. No account needed to download or run Blip.

1. **Extract the whole ZIP** and run **`BlipNext.exe`**. Leave `_internal` beside it. No separate Python install is needed.
2. **Click Wukong** to open the cloud. Pick **Draw**, **Guess**, **Focus**, or **Ask**. **‹ All tools** takes you back; **Close** hides the bubble.
3. To exit, choose **Close Blip** from the Windows system tray.

![Wukong with his four cloud tools](docs/blip-mascot.png)

- **Draw:** Blip adds a flourish based on your sketch. Your original ink stays untouched.
- **Guess:** 49 offline characters, animals, and objects, including Superman. If you stump Blip, send an optional clue to Wikipedia for possible matches.
- **Ask & Focus:** Search or read a local model’s answer inside the cloud, or start a quiet focus timer.

[See Draw inside the cloud](docs/blip-cloud-draw.png) · [Watch Blip roam](docs/blip-motion.gif) · [Build and test results](https://github.com/TahashiburRahman/blip/actions/workflows/release.yml)

<details>
<summary>Optional: use a local Ollama model</summary>

Start [Ollama](https://docs.ollama.com/quickstart) with a model installed. Open PowerShell in the extracted Blip folder and run:

```powershell
ollama list
$env:BLIP_LOCAL_MODEL = "your-installed-model"
.\BlipNext.exe
```

Use the exact model name shown by `ollama list`. **Ask local** stays on your device. **Search** and **Research** send your query to English Wikipedia only when you click.

</details>

<details>
<summary>Developer setup and preview limits</summary>

Use Python 3.10+ with Tcl/Tk:

```powershell
python -m pip install .
python -m blip_next.app
python -m unittest -v
```

Use `--reduced-motion` to start without roaming. Blip keeps roaming around the cloud while you type, click, or draw. The controls stay in place. See the release workflow for GUI and extracted-ZIP startup, duplicate-launch, shutdown, and relaunch checks; hands-on Windows 10/11 tray and display testing is still pending. Roaming is on the primary display only.

[Design and security notes](docs/design.md)

</details>
