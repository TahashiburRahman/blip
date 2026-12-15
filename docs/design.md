# Design and provenance

Blip’s art and implementation are original. The inspiration is visible public behavior, not copied proprietary source, assets, or the Akinator question bank.

| Inspiration | Blip 2.0 interpretation |
| --- | --- |
| Clippy | On-demand tools inside Blip’s speech bubble; no monitoring other apps. |
| Microsoft Agent's Genie, Merlin, Peedy and Robby | A small character whose pose responds to its activity, with a speech bubble for dialogue. |
| Akinator | An offline adaptive guessing game with undo and an optional, user-initiated clue search. Blip chooses splitting questions from its own deck; it does not reproduce Akinator’s private Limule engine or use its database. |
| eSheep | A desktop companion can perch and wander without opening a modal. |
| Oneko | Explicit opt-in cursor following in the pet's lane. |
| Shimeji | Drag the pet to rehome it and switch between small modular behaviors. |

Sources: [Microsoft Agent animation catalog](https://learn.microsoft.com/en-us/windows/win32/lwef/animation-lists-for-the-characters-available-from-microsoft), [eSheep remake](https://github.com/Adrianotiger/desktopPet), [Oneko code](https://sources.debian.org/src/oneko/1.2.sakura.6-14/oneko.c), [Shimeji behavior data](https://github.com/TigerHix/shimeji-ee/blob/master/conf/behaviors.xml), [Akinator FAQ](https://en.preprod.akinator.com/content/6/Everything-you-039-ve-always-wanted-to-know-about-Akinator).

Security boundaries: search is user initiated, outbound redirect following is disabled, local inference uses loopback without environment proxies, provider responses are capped, sources are displayed as plain text, and model output does not execute tools. Real accounts, private documents, and production services are not needed for tests.

The new feature set doesn't establish that 2.0 is faster or that its answers are better than previous versions. That requires a same-device benchmark and a named local model.

## 2.0 Remastered widget contract

- The mascot alone is visible on launch. Clicking it toggles a borderless cloud.
- Guess, Draw, Ask and Focus replace the contents of the same cloud. Back restores the compact menu. Close hides the cloud without quitting the mascot.
- Wukong art, the banana, roaming and the Windows tray stay unchanged.
- The cloud’s controls stay fixed while Blip patrols nearby. Large text and dark foregrounds are rendered directly, not inherited from the Windows button theme.
- Draw remixes local vector strokes with shape-based accents, without reading the desktop or overwriting the user’s ink.
- Ask and Guess searches stay inside Blip; Guess sends only an explicitly entered clue via Wikipedia when the user presses Search.
- The shipping target is Windows 10/11 x64; Linux/Xvfb is a rendering cross-check.
