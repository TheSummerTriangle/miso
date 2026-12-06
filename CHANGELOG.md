# Changelog

## 0.9.0 — A Fresh Coat (art direction milestone)
- Full art-direction pass on Miso's character artwork with her identity untouched: same charcoal fur, cream markings and pastel teal scarf, same 160x144 canvas and the same pose anchors (feet, head, scarf knot, tail base, ground shadow), so the tray icon, props, treasures, taskbar placement and every layout fit without changes. No gameplay, AI, networking or dependency changes.
- The look is now built from layered flat fills with soft opacity shading — deliberately no gradients, filters, masks or styles, staying inside Qt's SVG subset and keeping rendering cheap. New detail: two-ellipse ground shadow, tapered bezier tail with a shine sweep, loaf torso with chest bib and shading, cream paws with toe lines, ears with inner depth and fluff, cheek tufts and a small crown tuft, subtle blush, layered eyes (iris, pupil, two highlights, upper lid), a nose with a highlight, distinct mouths per expression, whiskers, and a scarf with folds, a highlight, a knot and a fringed tip.
- `tools/build_rig.py` was rewritten as a single-source-of-truth procedural generator: the 12 master pose SVGs, the 14 rig layer SVGs and the dev-only side-by-side pose preview (`previews/preview.html`) are all emitted from the same parts, replacing the old fragile index-based split.
- Rig polish in `MisoRig.qml` only where it follows the new art: re-centered pivots (tail `105,109`, torso `75,123.5`, head `72,92`, scarf-tip `95,101.5`) and sleeping paws now tuck inward. Every animation, timing, pose behavior and reduced-motion path is unchanged.
- New dev-only validation tooling (not shipped): `tools/check_pose.py` renders every master pose and rig layer through QtSvg — the same engine as QML — and verifies anatomy sample points, canvas envelope, clean layer coverage and the absence of unsupported SVG features; `tools/pose_frames.py` mirrors the rig transform table and `tools/render_preview.py` composites the layers with Qt-equivalent transforms into `previews/rig-<pose>.png` plus `previews/pose-sheet.png`, cross-checking the idle composite against the master pose at the anatomy samples.
- All existing tests pass unchanged (SVG parse + QML smoke, roaming, taskbar, window flags, awareness, life and treasure suites).

## 0.8.1 — A Little Music
- Two new musical activities built on the existing scene engine: "Doing a happy little dance" uses a new gentle `dance` pose on the layered rig (a soft beat-driven bounce and sway of head, paws and torso; fully static under reduced motion), and "Relaxed with her headphones" is a quiet multi-beat listening scene with new original miniature headphones artwork.
- Selection stays occasional and personality-shaped. The new `musicFactor` invites both activities only when media awareness is enabled and playback is identifiable via the existing MPRIS module; for the broad categories, Cozy leans to quiet listening to calm music, Adventurous to dancing to lively music, and Curious enjoys new sounds. Small base weights keep both part of Miso's own independent routine even without media, every factor is clamped, and the rare visitor stays untouched.
- She never reacts continuously to track changes: musical context is only consulted when an activity is chosen (on her own multi-second-to-minute cadence, with the media state polled at most every 20 s), so a new track can at most gently shift her next pick.
- Only Miso's own musical taste persists: bounded counts of her own completed activities under `musicTaste` in the existing QSettings file (`"dance:2,listen:1"`), recorded only when an activity actually finishes, never when interrupted. The taste parser whitelists her two activity keys, so the user's listening history, track titles, artists and URLs are never stored or read back. No audio recording, no network access, no external AI, no new monitoring mechanisms.
- Deterministic tests now cover the musical stories and assets, the personality × calm/lively preference ordering, the taste cap and privacy of the taste channel, and "music never dominates" sweeps; the headless Qt Quick smoke test parses all 38 SVG assets and renders the new dance pose. Existing animations, treasures, roaming (paused while dancing), journal, privacy toggles and tray-only behavior are unchanged (journal discovery total now derives from the activity list).

## 0.8.0 — Miso Awareness (Milestone 1)
- New optional, on-device context module (`awareness.py`): local time with a time-of-day category, meteorological season, a small fixed set of neutral calendar holidays, and — only when the user explicitly enables it — music playback state via the Linux MPRIS D-Bus interface plus the genre a player publishes on its own. Anything unavailable reads as a neutral "unknown".
- New "Awareness" submenu in Miso's right-click menu and the tray menu with independent toggles: local time context, seasons & holidays, media awareness and genre hints. Media awareness is OFF by default; disabling it stops the poll timer immediately, resets the media state to unknown and drops any in-flight reply.
- Activity selection (`Life.choose`) accepts an optional context and applies only gentle nudges — every multiplier is capped to [0.8, 1.3], unknown values change nothing, and the rare visitor encounter stays fully independent. Existing activities, stories, poses and animations are reused; Miso keeps her own personality and routines.
- Privacy: no screenshots, microphone, keystrokes, browser history or document inspection; no titles, artists, URLs or activity history collected or persisted (the MPRIS Metadata reply is inspected for `xesam:genre` only); no network requests or external AI. Media queries run off the GUI thread with short D-Bus timeouts and an absent, private or broken session bus degrades quietly.
- New focused tests with simulated environment states (`python3 tests/awareness_test.py`, no real bus needed) plus awareness sweeps in `node tests/life.test.cjs` proving the context is gentle, neutral when unknown and never dominant; the real MPRIS read path and all previous roaming/taskbar/journal/inventory behavior were verified against the live bus and window.
- Not in this milestone: active-window monitoring, current-events feeds, LLM integration and any new asset packs.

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
