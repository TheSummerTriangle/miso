#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os, sys, re, random, configparser
from pathlib import Path
from awareness import Awareness
# XWayland gives Qt's topmost and position flags normal window-manager semantics.
if os.environ.get('XDG_SESSION_TYPE') == 'wayland' and os.environ.get('DISPLAY'):
    os.environ.setdefault('QT_QPA_PLATFORM', 'xcb')
os.environ.setdefault('QT_QUICK_CONTROLS_STYLE', 'Basic')
from PySide6.QtCore import Qt, QObject, Slot, Property, Signal, QUrl, QSettings, QLockFile, QTimer, QRect, QPoint, QVariantAnimation, QEasingCurve
from PySide6.QtGui import QColor, QIcon
from PySide6.QtQuick import QQuickView, QQuickWindow
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu

BASE = Path(__file__).resolve().parent

def import_widget(settings):
    if settings.contains('life/birth') or settings.contains('migrationChecked'):
        return
    p = Path(os.environ.get('XDG_CONFIG_HOME', Path.home()/'.config'))/'plasma-org.kde.plasma.desktop-appletsrc'
    # Read only Miso's configuration from a single unambiguous widget instance.
    try:
        raw = p.read_text(encoding='utf-8')
        groups = re.split(r'(?m)^\[([^\n]+)\]\s*$', raw)
        sections = {groups[i].strip(): groups[i+1] for i in range(1,len(groups)-1,2)}
        ids = [k for k,v in sections.items() if re.fullmatch(r'Containments\]\[\d+\]\[Applets\]\[\d+', k) and re.search(r'(?m)^plugin=org\.thesummertriangle\.miso\s*$',v)]
        if len(ids)==1:
            data = sections.get(ids[0]+'][Configuration][General','')
            for line in data.splitlines():
                k, sep, v = line.partition('=')
                if sep and k in {'birth','temperament','pets','activities','discoveries','journal','lastRare','inventory'}:
                    if k in {'pets','activities'}:
                        try: v=max(0,int(v))
                        except ValueError: continue
                    settings.setValue('life/'+k,v)
    except (OSError,UnicodeError): pass
    settings.setValue('migrationChecked',True); settings.sync()

def pick_roam_target(x, y, w, h, avail, rng):
    # Pure helper: choose a gentle new top-left position for the companion
    # window inside the current screen's available geometry (panels excluded).
    minx, maxx = avail.x(), avail.x()+avail.width()-w
    miny, maxy = avail.y(), avail.y()+avail.height()-h
    if maxx < minx or maxy < miny: return None
    ty = max(miny, min(y, maxy))
    if maxx - minx < 40: return None
    dirs = [1, -1]; rng.shuffle(dirs)
    for d in dirs:
        tx = max(minx, min(maxx, x + d*rng.randint(120, 500)))
        if abs(tx - x) >= 40: return tx, ty, (1 if tx > x else -1), abs(tx - x)
    return None

class X11Skip:
    # Explicit EWMH integration via libX11 + ctypes (no extra packages).
    # _NET_WM_STATE_SKIP_TASKBAR/_NET_WM_STATE_SKIP_PAGER live on the X11
    # window itself, so KWin keeps Miso out of the task manager, the pager
    # and Alt+Tab even after a Plasma Shell restart re-manages the window.
    # On non-X11 backends (no DISPLAY) every call is a harmless no-op.
    ClientMessage=33; SubstructureNotify=1<<11; SubstructureRedirect=1<<8
    def __init__(self):
        import ctypes, ctypes.util
        self.lib=None; self.dpy=None
        if not os.environ.get('DISPLAY'): return
        try: lib=ctypes.CDLL(ctypes.util.find_library('X11') or 'libX11.so.6')
        except OSError: return
        c=ctypes
        lib.XOpenDisplay.restype=c.c_void_p
        lib.XInternAtom.restype=c.c_ulong; lib.XInternAtom.argtypes=[c.c_void_p,c.c_char_p,c.c_int]
        lib.XDefaultRootWindow.restype=c.c_ulong; lib.XDefaultRootWindow.argtypes=[c.c_void_p]
        lib.XGetWindowProperty.argtypes=[c.c_void_p,c.c_ulong,c.c_ulong,c.c_long,c.c_long,c.c_int,c.c_ulong,
            c.POINTER(c.c_ulong),c.POINTER(c.c_int),c.POINTER(c.c_ulong),c.POINTER(c.c_ulong),c.POINTER(c.POINTER(c.c_ubyte))]
        lib.XChangeProperty.argtypes=[c.c_void_p,c.c_ulong,c.c_ulong,c.c_ulong,c.c_int,c.c_int,c.c_void_p,c.c_int]
        class XCM(c.Structure):
            _fields_=[('type',c.c_int),('serial',c.c_ulong),('send_event',c.c_int),('display',c.c_void_p),
                      ('window',c.c_ulong),('message_type',c.c_ulong),('format',c.c_int),('_pad',c.c_int),('data',c.c_long*20)]
        self.XCM=XCM
        lib.XSendEvent.argtypes=[c.c_void_p,c.c_ulong,c.c_int,c.c_long,c.c_void_p]
        lib.XSync.argtypes=[c.c_void_p,c.c_int]; lib.XFree.argtypes=[c.c_void_p]
        self._ignore=c.CFUNCTYPE(c.c_int,c.c_void_p)(lambda ev:0)  # survive BadWindow races
        lib.XSetErrorHandler(self._ignore)
        dpy=lib.XOpenDisplay(None)
        if not dpy: return
        atom=lambda n: lib.XInternAtom(dpy,n.encode(),0)
        self.lib=lib; self.c=c; self.dpy=dpy; self._ignore_ref=self._ignore
        self.state=atom('_NET_WM_STATE'); self.add=atom('_NET_WM_STATE_ADD')
        self.skip=[atom('_NET_WM_STATE_SKIP_TASKBAR'),atom('_NET_WM_STATE_SKIP_PAGER')]
    def apply(self,win):
        if not self.dpy or not win: return
        lib,c=self.lib,self.c
        have=[]
        at=c.c_ulong(); fmt=c.c_int(); n=c.c_ulong(); after=c.c_ulong(); prop=c.POINTER(c.c_ubyte)()
        if lib.XGetWindowProperty(self.dpy,win,self.state,0,64,0,0,c.byref(at),c.byref(fmt),c.byref(n),c.byref(after),c.byref(prop))==0 and prop and fmt.value==32:
            arr=c.cast(prop,c.POINTER(c.c_ulong)); have=[arr[i] for i in range(n.value)]
        if prop: lib.XFree(prop)
        have=[a for a in have if a not in self.skip]+self.skip
        vals=(c.c_ulong*len(have))(*have)
        lib.XChangeProperty(self.dpy,win,self.state,4,32,0,vals,len(have))  # XA_ATOM, PropModeReplace
        root=lib.XDefaultRootWindow(self.dpy)
        for a in self.skip:  # one _NET_WM_STATE_ADD client message per atom
            ev=self.XCM(type=self.ClientMessage,serial=0,send_event=1,display=self.dpy,window=win,
                        message_type=self.state,format=32,data=(c.c_long*20)(self.add,a,0,1,0))
            lib.XSendEvent(self.dpy,root,0,self.SubstructureNotify|self.SubstructureRedirect,c.byref(ev))
        lib.XSync(self.dpy,0)

class CompanionView(QQuickView):
    # Qt destroys and recreates the native X11 window whenever window flags
    # change (pin, click-through) and show() always follows a recreation or
    # a hide/show cycle, so re-asserting the skip states from showEvent
    # covers every case where the property could be lost.
    def __init__(self,skip):
        super().__init__(); self.skip=skip
    def showEvent(self,event):
        super().showEvent(event)
        try: self.skip.apply(int(self.winId()))
        except (TypeError,ValueError,OverflowError): pass

class Controller(QObject):
    changed=Signal()
    roamStart=Signal(int)
    roamStopped=Signal()
    def __init__(self, app, view, settings, awareness=None):
        super().__init__(); self.app=app; self.view=view; self.settings=settings
        self.skip=getattr(view,'skip',None)
        self._pinned=settings.value('pinned',True,type=bool); self.click=False
        self._roaming=settings.value('roaming',True,type=bool)
        self._roamActive=False; self._dragging=False; self._rng=random.Random()
        self.tray=QSystemTrayIcon(QIcon(str(BASE/'contents/images/idle.svg')),self)
        self.tray.setToolTip('Miso — Desktop Companion')
        self.menu=QMenu()
        self.menu.addAction('Show Miso / restore input',self.showPet)
        self.menu.addAction('Hide Miso',self.hidePet)
        self.menu.addAction('Toggle always on top',lambda:self.setPinned(not self._pinned))
        self.roamAction=self.menu.addAction('Desktop roaming'); self.roamAction.setCheckable(True); self.roamAction.setChecked(self._roaming)
        self.roamAction.toggled.connect(self.setRoaming)
        if awareness is not None: self.addAwarenessMenu(awareness)
        self.menu.addSeparator(); self.menu.addAction('Quit Miso',self.quitPet)
        self.tray.setContextMenu(self.menu)
        if self.trayAvailable:
            self.tray.activated.connect(lambda reason: self.showPet() if reason==QSystemTrayIcon.ActivationReason.Trigger else None)
            self.tray.show()
        self.save_timer=QTimer(self); self.save_timer.setSingleShot(True); self.save_timer.setInterval(350); self.save_timer.timeout.connect(self.save)
        for signal in (view.xChanged,view.yChanged,view.widthChanged,view.heightChanged): signal.connect(lambda *_: self.save_timer.start())
        self.drag_timer=QTimer(self); self.drag_timer.setSingleShot(True); self.drag_timer.setInterval(600); self.drag_timer.timeout.connect(lambda: setattr(self,'_dragging',False))
        view.xChanged.connect(self.noteMove); view.yChanged.connect(self.noteMove)
        self.roam_anim=QVariantAnimation(self); self.roam_anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        self.roam_anim.valueChanged.connect(lambda p: self.view.setPosition(p))
        self.roam_anim.finished.connect(self.roamFinished)
        self.roam_timer=QTimer(self); self.roam_timer.setSingleShot(True); self.roam_timer.timeout.connect(self.roamTick)
        self.scheduleRoam()
        app.aboutToQuit.connect(self.save)
    def noteMove(self):
        if not self._roamActive: self._dragging=True
        self.drag_timer.start()
    @Property(bool,notify=changed)
    def roaming(self): return self._roaming
    def scheduleRoam(self):
        self.roam_timer.stop()
        if self._roaming: self.roam_timer.start(self._rng.randint(75,180)*1000)
    def roamTick(self):
        try:
            if not self._roaming or self._roamActive or self._dragging or not self.view.isVisible(): return
            if self.app.platformName() == 'wayland': return  # native Wayland ignores setPosition
            root=self.view.rootObject()
            if root is None or root.property('roamBlocked'): return
            geo=self.view.geometry()
            screen=self.app.screenAt(QPoint(geo.center())) or self.app.primaryScreen()
            avail=screen.availableGeometry()
            target=pick_roam_target(geo.x(),geo.y(),geo.width(),geo.height(),avail,self._rng)
            if target is None: return
            tx,ty,d,dist=target
            self._roamActive=True
            self.roam_anim.setStartValue(QPoint(geo.x(),geo.y())); self.roam_anim.setEndValue(QPoint(tx,ty))
            self.roam_anim.setDuration(max(2200,min(9000,int(dist*14))))
            self.roamStart.emit(d)
            self.roam_anim.start()
        finally:
            self.scheduleRoam()
    def roamFinished(self):
        if not self._roamActive: return
        self._roamActive=False
        self.roamStopped.emit()
    @Slot(bool)
    def setRoaming(self,b):
        self._roaming=b; self.settings.setValue('roaming',b); self.settings.sync()
        if self.roamAction.isChecked()!=b: self.roamAction.setChecked(b)
        if self._roamActive: self.roam_anim.stop()
        self.scheduleRoam(); self.changed.emit()
    def addAwarenessMenu(self,awareness):
        # Independent toggles mirrored from the QML menu; both write the same
        # QSettings keys through the Awareness object. Media stays off by default.
        self.awareness=awareness
        sub=self.menu.addMenu('Awareness')
        specs=[('Local time context','timeEnabled',awareness.setTimeEnabled),
               ('Seasons & holidays','seasonEnabled',awareness.setSeasonEnabled),
               ('Media awareness (MPRIS)','mediaEnabled',awareness.setMediaEnabled),
               ('Music genre hints','genreEnabled',awareness.setGenreEnabled)]
        self.awarenessActions=[]
        for label,prop,setter in specs:
            act=sub.addAction(label); act.setCheckable(True)
            act.setChecked(getattr(awareness,prop)); act.toggled.connect(setter)
            self.awarenessActions.append((act,prop))
        def sync():
            for act,prop in self.awarenessActions:
                want=getattr(awareness,prop)
                if act.isChecked()!=want: act.setChecked(want)
        awareness.changed.connect(sync)
    @Property(bool,notify=changed)
    def pinned(self): return self._pinned
    @Property(bool,constant=True)
    def trayAvailable(self): return QSystemTrayIcon.isSystemTrayAvailable()
    def flags(self):
        # A Tool window is a utility window: it stays out of the KDE task
        # manager and Alt+Tab while remaining a normal, draggable companion.
        flags=Qt.WindowType.Tool|Qt.WindowType.FramelessWindowHint
        if self._pinned: flags |= Qt.WindowType.WindowStaysOnTopHint
        if self.click: flags |= Qt.WindowType.WindowTransparentForInput
        return flags
    def applyFlags(self):
        visible=self.view.isVisible(); geometry=self.view.geometry()
        self.view.setFlags(self.flags())
        if visible:
            self.view.show()
            if self.app.platformName()=='xcb': self.view.setGeometry(geometry)
        self.reapplySkip()
        # Flag changes recreate the native window; once it is mapped again
        # KWin is authoritative, so re-assert via the deferred EWMH client
        # message path after the event loop settles.
        QTimer.singleShot(0,self.reapplySkip)
    def reapplySkip(self):
        # Keep the EWMH states effective across recreations, resizing and
        # pin/click-through toggles (the resize timer calls this too).
        if self.skip is None or self.app.platformName()!='xcb' or not self.view.isVisible(): return
        try: self.skip.apply(int(self.view.winId()))
        except (TypeError,ValueError,OverflowError): pass
    @Slot()
    def moveWindow(self):
        if self._roamActive: self.roam_anim.stop()
        self._dragging=True; self.drag_timer.start(); self.view.startSystemMove()
    @Slot(int,int)
    def resizePet(self,w,h): self.view.resize(w,h)
    @Slot(bool)
    def setPinned(self,b):
        self._pinned=b; self.applyFlags(); self.changed.emit(); self.save()
    @Slot(bool)
    def setClickThrough(self,b):
        if b and not self.trayAvailable: return
        self.click=b; self.applyFlags()
    @Slot()
    def showPet(self):
        self.setClickThrough(False); self.view.show(); self.view.raise_()
    @Slot()
    def hidePet(self):
        if self.trayAvailable: self.view.hide()
    @Slot()
    def quitPet(self): self.app.quit()
    def save(self):
        self.settings.setValue('pinned',self._pinned)
        self.settings.setValue('width',self.view.width()); self.settings.setValue('height',self.view.height())
        if self.app.platformName()=='xcb': self.settings.setValue('geometry',self.view.geometry())
        self.settings.sync(); self.reapplySkip()

def main():
    app=QApplication(sys.argv); app.setOrganizationName('TheSummerTriangle'); app.setApplicationName('Miso'); app.setDesktopFileName('org.thesummertriangle.miso-companion')
    app.setQuitOnLastWindowClosed(not QSystemTrayIcon.isSystemTrayAvailable())
    runtime=Path(os.environ.get('XDG_RUNTIME_DIR',str(Path.home()/'.cache'))); runtime.mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(runtime/'miso-companion.lock'))
    if not lock.tryLock(0): print('Miso is already running. Use the tray icon to show her.'); return 0
    settings=QSettings(); import_widget(settings)
    QQuickWindow.setDefaultAlphaBuffer(True)
    view=CompanionView(X11Skip()); view.setTitle('Miso Companion'); view.setColor(QColor('transparent')); view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    awareness=Awareness(settings)  # optional on-device context; media queries off by default
    ctrl=Controller(app,view,settings,awareness); view.setFlags(ctrl.flags()); view.rootContext().setContextProperty('companion',ctrl)
    view.rootContext().setContextProperty('awareness',awareness)
    view.setSource(QUrl.fromLocalFile(str(BASE/'contents/ui/Companion.qml')))
    if view.status()==QQuickView.Status.Error:
        for err in view.errors(): print(err.toString(),file=sys.stderr)
        return 1
    w=max(160,min(600,settings.value('width',300,type=int))); h=max(120,min(480,settings.value('height',210,type=int)))
    view.resize(w,h)
    if app.platformName()=='xcb':
        saved=settings.value('geometry',QRect(),type=QRect)
        if saved.isValid() and any(s.availableGeometry().contains(saved.center()) for s in app.screens()): view.setPosition(saved.topLeft())
        else:
            r=app.primaryScreen().availableGeometry(); view.setPosition(r.right()-w-20,r.bottom()-h-25)
    view.show(); return app.exec()

if __name__=='__main__': sys.exit(main())
