#!/usr/bin/env python3
"""Focused checks for v0.8.0 Miso Awareness (no real D-Bus, no network).

Pure functions: time-of-day categories, meteorological seasons, selected
holidays and the calm/lively genre mood.
Simulated environment states: fake MPRIS clients (playing with genres,
paused, no players, broken bus) drive query_mpris and the Awareness state
machine. Media awareness must default off, disabling it must stop polls,
late replies must be dropped, and the context snapshot must never carry
titles, artists, URLs or history — only the documented coarse keys.
"""
import os
import sys
import types
import datetime
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="miso-awareness-")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QCoreApplication, QSettings

import awareness
from awareness import (time_of_day, season_of, holiday_of, genre_mood,
                       query_mpris, sanitize_genres, Awareness)


def pure_checks():
    for hour, want in [(0, "night"), (4, "night"), (5, "morning"), (11, "morning"),
                       (12, "afternoon"), (16, "afternoon"), (17, "evening"),
                       (21, "evening"), (22, "night"), (23, "night")]:
        assert time_of_day(hour) == want, f"hour {hour} -> {want}"
    for month, want in [(1, "winter"), (2, "winter"), (12, "winter"), (3, "spring"),
                        (5, "spring"), (6, "summer"), (8, "summer"), (9, "autumn"),
                        (11, "autumn")]:
        assert season_of(datetime.date(2026, month, 15)) == want
    assert holiday_of(datetime.date(2026, 1, 1)) == "new_year"
    assert holiday_of(datetime.date(2026, 2, 2)) == "groundhog"
    assert holiday_of(datetime.date(2026, 4, 1)) == "april_fools"
    assert holiday_of(datetime.date(2026, 10, 31)) == "halloween"
    assert holiday_of(datetime.date(2026, 12, 21)) == "midwinter"
    assert holiday_of(datetime.date(2026, 7, 4)) is None, "ordinary days stay quiet"
    assert genre_mood(["Jazz", "Ambient"]) == "calm"
    assert genre_mood(["Heavy Metal"]) == "lively"
    assert genre_mood(["Jazz", "Drum and Bass"]) is None, "mixed moods stay neutral"
    assert genre_mood(["unknown genre"]) is None
    assert genre_mood([]) is None and genre_mood(None) is None
    big = sanitize_genres(["x" * 80] * 9)
    assert len(big) == 5 and all(len(g) <= 40 for g in big)
    print("PASS: time-of-day, seasons, selected holidays and genre mood")


class FakeClient:
    """Simulated MPRIS bus states; also counts genre lookups."""
    def __init__(self, players=(), statuses=None, genres=None, broken=False):
        self.players_ = list(players)
        self.statuses = statuses or {}
        self.genres = genres or {}
        self.broken = broken
        self.genre_calls = 0

    def players(self):
        if self.broken:
            raise RuntimeError("session bus is gone")
        return self.players_

    def playback(self, name):
        return self.statuses.get(name, "playing").lower()

    def genre(self, name):
        self.genre_calls += 1
        return self.genres.get(name, [])


class FakeProbe:
    """Stands in for the QThread probe so state-machine checks stay sync."""
    def __init__(self, result):
        self.result = result
        self.handlers = []
        self.done = types.SimpleNamespace(connect=self.handlers.append)

    def start(self):
        for handler in self.handlers:
            handler(*self.result)

    def isRunning(self):
        return False


def query_checks():
    assert query_mpris(None) == ("unknown", []), "no bus -> neutral unknown"
    assert query_mpris(FakeClient(broken=True)) == ("unknown", [])
    assert query_mpris(FakeClient()) == ("none", [])
    one = FakeClient(players=["org.mpris.MediaPlayer2.player"],
                     statuses={"org.mpris.MediaPlayer2.player": "playing"},
                     genres={"org.mpris.MediaPlayer2.player": ["Jazz", "Lo-Fi"]})
    status, genres = query_mpris(one)
    assert status == "playing" and genres == ["jazz", "lo-fi"]
    assert query_mpris(FakeClient(players=["a"], statuses={"a": "Paused"}))[0] == "paused"
    assert query_mpris(FakeClient(players=["a"], statuses={"a": "Stopped"}))[0] == "stopped"
    mixed = FakeClient(players=["a", "b"], statuses={"a": "Paused", "b": "Playing"},
                       genres={"b": ["Tech House"]})
    status, genres = query_mpris(mixed)
    assert status == "playing" and genres == ["tech house"]
    broken_meta = FakeClient(players=["a"], genres={})
    status, genres = query_mpris(broken_meta)
    assert status == "playing" and genres == [], "player without genre stays silent"
    print("PASS: simulated MPRIS states: playing, paused, stopped, none, broken bus")


def make_awareness():
    settings = QSettings()
    settings.clear(); settings.sync()
    clock = lambda: datetime.datetime(2026, 12, 21, 23, 30)
    aw = Awareness(settings, clock=clock)
    aw._make_probe = lambda: None  # never touch a real bus in tests
    return aw


def state_checks():
    aw = make_awareness()
    # Defaults: awareness on, media OFF, everything else neutral.
    assert aw.enabled and aw.mediaEnabled is False
    assert aw.mediaStatus == "unknown"
    ctx = aw.snapshot()
    assert ctx == {"timeOfDay": "night", "season": "winter", "holiday": "midwinter"}
    assert not aw.media_timer.isActive(), "media poll must not run while disabled"

    probe_calls = []
    aw._make_probe = lambda: (probe_calls.append(1), FakeProbe(("playing", ["folk"])))[1]
    aw.setMediaEnabled(True)
    assert probe_calls, "enabling media awareness schedules a query"
    ctx = aw.snapshot()
    assert ctx["mediaStatus"] == "playing" and ctx["mediaMood"] == "calm"

    aw.setMediaEnabled(False)
    assert aw.mediaStatus == "unknown", "disabling resets to the neutral unknown"
    assert "mediaStatus" not in aw.snapshot()
    assert not aw.media_timer.isActive(), "disabling media awareness stops polling"
    aw.pollMedia(); aw.pollMedia()
    assert len(probe_calls) == 1, "no media queries may run after disabling"

    # Late replies after a disable are discarded.
    p = FakeProbe(("playing", ["metal"]))
    aw._make_probe = lambda: p
    aw._onMediaDone("playing", ["metal"])
    assert aw.mediaStatus == "unknown" and "mediaMood" not in aw.snapshot()

    # Independent flags: turning seasons off keeps the time context, etc.
    aw2 = make_awareness()
    aw2.setSeasonEnabled(False)
    assert aw2.snapshot() == {"timeOfDay": "night"}
    aw2.setTimeEnabled(False)
    assert aw2.snapshot() == {}
    aw2.setSeasonEnabled(True)
    assert aw2.snapshot() == {"season": "winter", "holiday": "midwinter"}
    aw2.setEnabled(False)
    assert aw2.snapshot() == {} and not aw2.media_timer.isActive()

    # Genre hints stay off when the toggle is off even while playing.
    aw3 = make_awareness()
    aw3.setGenreEnabled(False)
    aw3.setMediaEnabled(True)
    aw3._onMediaDone("playing", ["jazz"])
    ctx = aw3.snapshot()
    assert ctx["mediaStatus"] == "playing" and "mediaMood" not in ctx

    # Privacy hygiene: only documented coarse keys ever reach the context.
    aw4 = make_awareness()
    aw4.setMediaEnabled(True)
    aw4._onMediaDone("playing", ["classical", "x" * 200])
    for ctx in (aw4.snapshot(), make_awareness().snapshot(), aw2.snapshot()):
        assert set(ctx) <= {"timeOfDay", "season", "holiday", "mediaStatus", "mediaMood"}
        for key in ("title", "artist", "url", "album", "position", "favorite", "history"):
            assert key not in ctx
    assert all(len(g) <= 40 for g in aw4._genres), "genre strings are bounded"

    # Settings persist under the existing QSettings file.
    aw5 = make_awareness()  # clears stored flags first
    aw5.setMediaEnabled(True)
    assert QSettings().value("awareness/media", False, type=bool) is True, "toggle not persisted"
    aw5.setMediaEnabled(False)
    fresh = Awareness(QSettings(), clock=lambda: datetime.datetime(2026, 6, 1, 9, 0))
    assert fresh.mediaEnabled is False, "reloaded awareness must keep media off by default"
    assert fresh.snapshot() == {"timeOfDay": "morning", "season": "summer"}
    print("PASS: media off by default, disable stops queries, keys stay coarse, flags persist")


def privacy_static_checks():
    # Scan real code only: comments and docstrings may describe the contract.
    import io
    import tokenize
    with tokenize.open(str(Path(awareness.__file__))) as handle:
        code = " ".join(tok.string for tok in tokenize.generate_tokens(handle.readline)
                        if tok.type not in (tokenize.STRING, tokenize.COMMENT,
                                            tokenize.NL, tokenize.NEWLINE))
    forbidden = ("screenshot", "microphone", "keystroke", "http://", "https://",
                 "socket", "urllib", "requests", "subprocess", "os.system", "open(")
    lowered = code.lower()
    for token in forbidden:
        assert token not in lowered, f"unexpected capability {token!r} in awareness.py"
    print("PASS: no network, screenshot, microphone, keystroke or process code paths")


def main():
    app = QCoreApplication(sys.argv[:1])
    pure_checks()
    query_checks()
    state_checks()
    privacy_static_checks()
    print("PASS: awareness context is small, simulated and privacy-preserving")
    return 0


if __name__ == "__main__":
    sys.exit(main())
