# Changelog

## 0.7.1 — Out of the Task Manager for Good
- The Qt tool-window hint alone was not enough: Miso reappeared in the KDE task manager after Plasma Shell restarted. The companion window now explicitly requests the EWMH `_NET_WM_STATE_SKIP_TASKBAR` and `_NET_WM_STATE_SKIP_PAGER` window states on X11/XWayland via a small libX11 + ctypes integration (no new packages), merging with existing states so always-on-top (`_NET_WM_STATE_ABOVE`) is preserved.
- Because the states live on the window itself and are re-asserted on every show, native-window recreation (pin and click-through toggles), hide/show cycles and the resize timer path, KWin keeps Miso out of the task manager, the pager and Alt+Tab across Plasma Shell restarts.
- Non-X11 backends and missing displays are handled gracefully (the X11 path simply stays inactive); the system tray icon, application-menu launcher, roaming, dragging, animations, memories and inventory are unchanged. No KDE window rules or Plasma configuration were touched.
- New real-window check (`python3 tests/taskbar_test.py`, skips off X11): independent `xprop` verification of the skip states across first show, hide/show, always-on-top toggles, click-through toggles and resizing.

## 0.7.0 — A Little Walk
- Miso now occasionally wanders to a different spot on her monitor: the actual transparent companion window moves, roughly every 75–180 seconds, over a gentle 2–9 second glide using the existing walk animation and facing.
- Travel is clamped to the current monitor's available desktop geometry, avoiding panels and screen edges; a window left partly outside is nudged back in. Multi-monitor exploration is a later milestone.
- Roaming pauses while dragging, sleeping, handling props, petting, hovering, walking a story beat, with the journal, treasure panel or right-click menu open, and when reduced motion is enabled.
- "Desktop roaming" toggle added to both the tray menu and Miso's right-click menu; the preference persists across launches and defaults to on.
- Manual positioning, always-on-top, click-through, tray-only (tool window) behavior and all saved memories are unchanged.
- New focused roaming test (`python3 tests/roaming_test.py`): geometry clamping plus an offscreen check that the real window moves, stays in bounds and respects the toggle.

## 0.6.1 — Quiet in the task switcher
- Present the floating companion as a Qt tool window so she no longer appears in the KDE task manager or Alt+Tab.
- The system tray icon, always-on-top, dragging, right-click menu, resizing, click-through, hide/restore and all saved state are unchanged.

## 0.6.0 — Little Treasures
- Add persistent, versioned possessions stored in the existing QSettings file as `inventory`; birth date, temperament, journal, pet count and discoveries are preserved.
- Add six original treasures (little blue book, moonstone, stuffed rabbit, teacup, potted plant, cozy pillow) as lightweight Catppuccin-inspired SVG art.
- Each treasure is awarded once, only when its story outcome beat is actually reached; interrupted or closed activities award nothing.
- Acquisitions are recorded as discoveries in Miso's existing journal and persist exactly once.
- Owned possessions gently influence later activity selection and keep usage counts and favorites.
- Add a compact, scrollable Treasure panel with discovery dates, favorites and an empty state; open it from the right-click menu.
- Add deterministic inventory, acquisition, reward and asset tests plus a headless Qt Quick render smoke test.
- Keep Miso offline and dependency-free; no network requests, LLM or new runtime packages.

Built with the local Vega AI fleet: Treasures.js (Vega), TreasurePanel.qml (Altair), life rewards (Deneb) and original SVG art (Atlas/Strata), integrated and validated by the coordinator.

## 0.4.0
- Split Miso Companion from Mocha Stars into a standalone Git project.
- Multi-stage routines, branching fishing result, simple stepping poses, hopping, stretching and peeking.
- Optional activity captions; persistent preference.
- Preserve the existing personality, journal, position and pet count during upgrades.
- Keep the app alive when hidden if a system tray is available.
- Back up previous application files when installing.

Native Qt/Plasma testing pending. Movement remains within the floating window; artwork is sprite-based, not fully hand-animated.

## 0.5.0 — Bringing Her to Life
- Split the existing art into separately animated head, torso, paws, scarf and tail layers.
- Walking cycles stop when travel ends; breathing, tail sways, head tilt, hopping and stretches use layered motion.
- Seated reading, tea and fishing scenes; a lowered sleeping pose.
- Blink overlay no longer overwrites the story's facial expression. Added reduced-motion preference.
- Retain all existing saved history and companion controls. No network or runtime dependencies added.
