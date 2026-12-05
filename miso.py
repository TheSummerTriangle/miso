#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os, sys, re, configparser
from pathlib import Path
# XWayland gives Qt's topmost and position flags normal window-manager semantics.
if os.environ.get('XDG_SESSION_TYPE') == 'wayland' and os.environ.get('DISPLAY'):
    os.environ.setdefault('QT_QPA_PLATFORM', 'xcb')
os.environ.setdefault('QT_QUICK_CONTROLS_STYLE', 'Basic')
from PySide6.QtCore import Qt, QObject, Slot, Property, Signal, QUrl, QSettings, QLockFile, QTimer, QRect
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

class Controller(QObject):
    changed=Signal()
    def __init__(self, app, view, settings):
        super().__init__(); self.app=app; self.view=view; self.settings=settings
        self._pinned=settings.value('pinned',True,type=bool); self.click=False
        self.tray=QSystemTrayIcon(QIcon(str(BASE/'contents/images/idle.svg')),self)
        self.tray.setToolTip('Miso — Desktop Companion')
        self.menu=QMenu()
        self.menu.addAction('Show Miso / restore input',self.showPet)
        self.menu.addAction('Hide Miso',self.hidePet)
        self.menu.addAction('Toggle always on top',lambda:self.setPinned(not self._pinned))
        self.menu.addSeparator(); self.menu.addAction('Quit Miso',self.quitPet)
        self.tray.setContextMenu(self.menu)
        if self.trayAvailable:
            self.tray.activated.connect(lambda reason: self.showPet() if reason==QSystemTrayIcon.ActivationReason.Trigger else None)
            self.tray.show()
        self.save_timer=QTimer(self); self.save_timer.setSingleShot(True); self.save_timer.setInterval(350); self.save_timer.timeout.connect(self.save)
        for signal in (view.xChanged,view.yChanged,view.widthChanged,view.heightChanged): signal.connect(lambda *_: self.save_timer.start())
        app.aboutToQuit.connect(self.save)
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
    @Slot()
    def moveWindow(self): self.view.startSystemMove()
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
        self.settings.sync()

def main():
    app=QApplication(sys.argv); app.setOrganizationName('TheSummerTriangle'); app.setApplicationName('Miso'); app.setDesktopFileName('org.thesummertriangle.miso-companion')
    app.setQuitOnLastWindowClosed(not QSystemTrayIcon.isSystemTrayAvailable())
    runtime=Path(os.environ.get('XDG_RUNTIME_DIR',str(Path.home()/'.cache'))); runtime.mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(runtime/'miso-companion.lock'))
    if not lock.tryLock(0): print('Miso is already running. Use the tray icon to show her.'); return 0
    settings=QSettings(); import_widget(settings)
    QQuickWindow.setDefaultAlphaBuffer(True)
    view=QQuickView(); view.setTitle('Miso Companion'); view.setColor(QColor('transparent')); view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    ctrl=Controller(app,view,settings); view.setFlags(ctrl.flags()); view.rootContext().setContextProperty('companion',ctrl)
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
