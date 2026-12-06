# SPDX-License-Identifier: GPL-3.0-or-later
"""Miso Awareness: a small, optional, on-device environmental context.

Privacy contract (enforced by design, checked by tests/awareness_test.py):
- Reads only coarse signals: local clock, calendar date and, when the user
  explicitly enables media awareness, the MPRIS PlaybackStatus property and
  the xesam:genre field that a music player chooses to publish.
- Media titles, artists, URLs, playlists, window contents and user activity
  are never read, returned or persisted; the Metadata reply is inspected for
  the genre field only and the rest is discarded in the same call.
- No network requests, no external services, no history. All settings live
  in the existing QSettings file; disabling media awareness stops polling
  immediately and resets the media state to neutral "unknown".
"""
import os
import datetime
from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot, Property

STATUS_UNKNOWN = "unknown"

def time_of_day(hour):
    if hour < 5 or hour >= 22: return "night"
    if hour < 12: return "morning"
    if hour < 17: return "afternoon"
    return "evening"

def season_of(date):
    # Meteorological seasons (northern hemisphere); date is a date/datetime.
    m = date.month
    if m in (12, 1, 2): return "winter"
    if m in (3, 4, 5): return "spring"
    if m in (6, 7, 8): return "summer"
    return "autumn"

# A short, deliberately secular and neutral set of fixed calendar days.
HOLIDAYS = {(1, 1): "new_year", (2, 2): "groundhog", (4, 1): "april_fools",
            (10, 31): "halloween", (12, 21): "midwinter"}

def holiday_of(date):
    return HOLIDAYS.get((date.month, date.day))

CALM_GENRES = ("ambient", "classical", "jazz", "lofi", "lo-fi", "folk",
               "acoustic", "chill", "instrumental", "new age", "soundtrack",
               "easy listening", "ballad")
LIVELY_GENRES = ("rock", "metal", "punk", "electronic", "techno", "house",
                 "dance", "disco", "drum", "hip hop", "hip-hop", "funk",
                 "polka", "samba", "celtic")

def genre_mood(genres):
    if not genres: return None
    calm = lively = 0
    for g in genres:
        t = str(g).lower()
        calm += any(k in t for k in CALM_GENRES)
        lively += any(k in t for k in LIVELY_GENRES)
    if calm > lively: return "calm"
    if lively > calm: return "lively"
    return None

def sanitize_genres(values, limit=5, cap=40):
    out = []
    for v in values or []:
        s = str(v).strip().lower()
        if s:
            out.append(s[:cap])
            if len(out) >= limit: break
    return out

class MprisClient:
    # Thin, lazy wrapper over dbus-python; all failures surface as
    # exceptions that query_mpris turns into the neutral unknown state.
    PREFIX = "org.mpris.MediaPlayer2."
    IFACE = "org.mpris.MediaPlayer2"
    PATH = "/org/mpris/MediaPlayer2"
    def __init__(self, bus, timeout=0.4):
        import dbus
        self.dbus = dbus; self.bus = bus; self.timeout = timeout
    def players(self):
        obj = self.bus.get_object("org.freedesktop.DBus", "/org/freedesktop/DBus")
        names = obj.ListNames(dbus_interface="org.freedesktop.DBus")
        return sorted(str(n) for n in names if str(n).startswith(self.PREFIX))
    def _props(self, name):
        obj = self.bus.get_object(name, self.PATH)
        return self.dbus.Interface(obj, "org.freedesktop.DBus.Properties")
    def playback(self, name):
        return str(self._props(name).Get(self.IFACE, "PlaybackStatus", timeout=self.timeout)).lower()
    def genre(self, name):
        # Metadata also carries title/artist/url; only xesam:genre is read
        # out of the reply and everything else is dropped here.
        meta = self._props(name).Get(self.IFACE, "Metadata", timeout=self.timeout)
        g = meta.get("xesam:genre")
        if g is None: return []
        return [g] if isinstance(g, str) else list(g)

def query_mpris(client, max_players=3):
    """Return (status, genres) for the session's MPRIS players.

    status is one of playing | paused | stopped | none | unknown; genres
    are the sanitized genre strings a playing player explicitly publishes.
    """
    if client is None: return (STATUS_UNKNOWN, [])
    try:
        players = [str(p) for p in client.players()][:max_players]
    except Exception:
        return (STATUS_UNKNOWN, [])
    if not players: return ("none", [])
    statuses = []
    for name in players:
        try: statuses.append(client.playback(name))
        except Exception: pass
    if "playing" in statuses: status = "playing"
    elif "paused" in statuses: status = "paused"
    elif "stopped" in statuses: status = "stopped"
    else: status = STATUS_UNKNOWN
    genres = []
    if status == "playing":
        for name in players:
            try:
                if client.playback(name) == "playing":
                    try: genres = client.genre(name)
                    except Exception: genres = []
                    break
            except Exception: pass
    return (status, sanitize_genres(genres))

class MediaProbe(QThread):
    # Media queries run off the GUI thread with short D-Bus timeouts, so
    # an absent or busy session bus never blocks Miso's animation loop.
    done = Signal(str, list)
    def __init__(self, client_factory):
        super().__init__()
        self._factory = client_factory
    def run(self):
        try:
            status, genres = query_mpris(self._factory())
        except Exception:
            status, genres = STATUS_UNKNOWN, []
        self.done.emit(status, genres)

class Awareness(QObject):
    changed = Signal()
    MEDIA_POLL_MS = 20000

    def __init__(self, settings, clock=datetime.datetime.now):
        super().__init__()
        self.settings = settings
        self._clock = clock
        flag = lambda key, default: settings.value(key, default, type=bool)
        self._enabled = flag("awareness/enabled", True)
        self._time = flag("awareness/time", True)
        self._seasons = flag("awareness/seasons", True)
        self._media = flag("awareness/media", False)   # privacy: off by default
        self._genre = flag("awareness/genre", True)
        self._media_status = STATUS_UNKNOWN
        self._genres = []
        self._probe = None
        self._make_probe = lambda: MediaProbe(self._default_client)
        self.media_timer = QTimer(self)
        self.media_timer.setInterval(self.MEDIA_POLL_MS)
        self.media_timer.timeout.connect(self.pollMedia)
        self._sync_media_timer()

    def _default_client(self):
        try:
            import dbus
            addr = os.environ.get("DBUS_SESSION_BUS_ADDRESS")
            if not addr: return None
            # One connection per probe thread: never share a bus connection.
            return MprisClient(dbus.bus.BusConnection(addr))
        except Exception:
            return None

    def _sync_media_timer(self):
        active = self._enabled and self._media
        if active:
            if not self.media_timer.isActive(): self.media_timer.start()
            self.pollMedia()
        else:
            self.media_timer.stop()

    def pollMedia(self):
        if not self._enabled or not self._media: return
        if self._probe is not None and self._probe.isRunning(): return
        probe = self._make_probe()
        if probe is None: return
        probe.done.connect(self._onMediaDone)
        self._probe = probe
        probe.start()

    def _onMediaDone(self, status, genres):
        # Replies that arrive after media awareness was switched off are
        # discarded: disabling media awareness stops media queries.
        if not self._media: return
        self._media_status = status if status in ("playing", "paused", "stopped", "none") else STATUS_UNKNOWN
        self._genres = sanitize_genres(genres) if self._genre else []
        self.changed.emit()

    @Slot(bool)
    def setEnabled(self, value): self._update("awareness/enabled", "_enabled", value)
    @Slot(bool)
    def setTimeEnabled(self, value): self._update("awareness/time", "_time", value)
    @Slot(bool)
    def setSeasonEnabled(self, value): self._update("awareness/seasons", "_seasons", value)
    @Slot(bool)
    def setMediaEnabled(self, value): self._update("awareness/media", "_media", value)
    @Slot(bool)
    def setGenreEnabled(self, value): self._update("awareness/genre", "_genre", value)

    def _update(self, key, attr, value):
        value = bool(value)
        if value == getattr(self, attr): return
        setattr(self, attr, value)
        self.settings.setValue(key, value)
        self.settings.sync()
        if attr in ("_media", "_enabled"):
            if attr == "_media":
                self._media_status = STATUS_UNKNOWN
                self._genres = []
            self._sync_media_timer()
        self.changed.emit()

    @Slot(result="QVariantMap")
    def snapshot(self):
        """Context for activity selection: coarse keys only, never history."""
        if not self._enabled: return {}
        now = self._clock()
        ctx = {}
        if self._time: ctx["timeOfDay"] = time_of_day(now.hour)
        if self._seasons:
            ctx["season"] = season_of(now)
            holiday = holiday_of(now)
            if holiday: ctx["holiday"] = holiday
        if self._media: ctx["mediaStatus"] = self._media_status
        if self._media and self._genre and self._media_status == "playing":
            mood = genre_mood(self._genres)
            if mood: ctx["mediaMood"] = mood
        return ctx

    @Property(bool, notify=changed)
    def enabled(self): return self._enabled
    @Property(bool, notify=changed)
    def timeEnabled(self): return self._time
    @Property(bool, notify=changed)
    def seasonEnabled(self): return self._seasons
    @Property(bool, notify=changed)
    def mediaEnabled(self): return self._media
    @Property(bool, notify=changed)
    def genreEnabled(self): return self._genre
    @Property(str, notify=changed)
    def mediaStatus(self): return self._media_status
