# Design and provenance

Blip’s art and implementation are original. The inspiration is visible public behavior, not copied proprietary source, assets, or the Akinator question bank.

| Inspiration | Blip 2.0 interpretation |
| --- | --- |
| Clippy | A hint button that explains the current Blip room when requested; no monitoring other apps. |
| Microsoft Agent's Genie, Merlin, Peedy and Robby | A small character whose pose responds to its activity, with a separate panel for dialogue. |
| Akinator | A deterministic local guessing game. The next binary question is the one that best divides the remaining candidates. This is not a claim about Akinator’s private algorithm. |
| eSheep | A desktop companion can perch and wander without opening a modal. |
| Oneko | Explicit opt-in cursor following in the pet's lane. |
| Shimeji | Drag the pet to rehome it and switch between small modular behaviors. |

Sources: [Microsoft Agent animation catalog](https://learn.microsoft.com/en-us/windows/win32/lwef/animation-lists-for-the-characters-available-from-microsoft), [eSheep remake](https://github.com/Adrianotiger/desktopPet), [Oneko code](https://sources.debian.org/src/oneko/1.2.sakura.6-14/oneko.c), [Shimeji behavior data](https://github.com/TigerHix/shimeji-ee/blob/master/conf/behaviors.xml), [Akinator FAQ](https://en.preprod.akinator.com/content/6/Everything-you-039-ve-always-wanted-to-know-about-Akinator).

Security boundaries: search is user initiated, outbound redirect following is disabled, local inference uses loopback without environment proxies, provider responses are capped, sources are displayed as plain text, and model output does not execute tools. Real accounts, private documents, and production services are not needed for tests.

The new feature set doesn't establish that 2.0 is faster or that its answers are better than the stable release. That requires a same-device benchmark and a named local model.

## Alpha.4 motion and art contract

Keep the original circlet, red scarf, staff and blue cloud. The opposite hand holds the banana; the drawing pose lifts it. Keep startup mascot-only, with no options cloud until the mascot is clicked. Focus, reduced motion and dragging stop roaming. When roaming, use monotonic time, bounded updates and eased edge turns rather than pixels per callback. Body lean, cloth lag and cloud bob are separate, bounded pose channels. The animation preview is captured from the live Linux test canvas. The Windows packaged startup smoke test is separate from on-device tray and display scaling checks.
