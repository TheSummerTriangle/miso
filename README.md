# Miso Companion 0.6.0 — Little Treasures
A standalone transparent Qt Quick companion. Miso lives quietly alongside your applications. Original character and artwork retained; activities have multiple timed scenes, movement and variable outcomes, and now leave behind small possessions she keeps across sessions. GPL-3.0-or-later.

Quit only Miso from its tray menu before upgrading (leave other apps running). The installer backs up the previous application files and retains the existing QSettings history. Install on Kubuntu 26.04: `bash install.sh` (optional `--autostart`). Start from the menu or `~/.local/bin/miso`. No Plasma restart. The old widget remains installed; remove it only after checking the standalone app. If one saved widget instance is found, the app attempts to import its history once; future changes are separate. The app does not write Plasma's widget configuration. Keep the old widget if you need its history as a backup.

Drag the small handle, click Miso to pet her, right-click for size, journal, treasures, keep-above, hide and exit. Click-through is only offered when a system tray is detected; use the Miso tray icon to restore input. If the tray disappears, quit with `pkill -f '^/usr/bin/python3 .*/miso-companion/miso.py$'` and reopen; click-through resets each launch. On Plasma Wayland the app uses XWayland when available; the desktop session remains Wayland. If it isn't above normal windows, open the KDE window menu with Alt+F3 while Miso is active and select More Actions > Keep Above Others. Fullscreen apps and lock screens may cover it. For a native Wayland test: `QT_QPA_PLATFORM=wayland ~/.local/bin/miso` (placement and pinning controlled by KWin).

Autostart can be disabled by removing `~/.config/autostart/org.thesummertriangle.miso-companion.desktop`. To uninstall, quit Miso, remove that file (if present), `~/.local/share/applications/org.thesummertriangle.miso-companion.desktop`, `~/.local/bin/miso`, and `~/.local/share/miso-companion`. State under `~/.config/TheSummerTriangle/Miso.conf` remains unless manually removed.

Validation: Python compilation, shell syntax, SVG parsing, deterministic story/selection and inventory/acquisition tests (`node tests/life.test.cjs`, `node tests/treasures.test.cjs`) and a headless Qt Quick render smoke test (`QT_QPA_PLATFORM=offscreen python3 tests/qml_smoke.py`). Qt runtime, tray and KWin behavior require on-device testing. No network requests or AI inference.

## Development

This repository is independent of Mocha Stars. Run `python3 miso.py` with the Qt runtime installed. Use `node tests/life.test.cjs` for the pure story engine. Qt Quick integration and compositor behavior must be verified on a real KDE session.

New in 0.5.0: independently animated paws, tail, scarf, head and torso using the original art. Sitting and sleeping poses, reduced-motion option and motion tied to walking travel. Regenerate the transparent SVG layers with `python3 tools/build_rig.py`.

New in 0.6.0: small persistent possessions. `contents/ui/Treasures.js` is a pure, versioned inventory layer stored in the existing QSettings file under `inventory`; `contents/ui/TreasurePanel.qml` shows her collection with discovery dates and favorites. Rewards are attached to specific story outcome beats in `contents/ui/Life.js`, so an interrupted activity never awards anything. Existing birth date, temperament, journal, pet count and discoveries are preserved. Treasures gently influence later activities and never require care. Next: longer multi-day stories. No network or model dependency.
