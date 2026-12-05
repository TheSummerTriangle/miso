# Changelog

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
