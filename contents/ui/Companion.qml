// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls as Controls
import QtCore

Item {
    id: root
    Settings {
        id: life
        category: "life"
        property string birth: ""
        property string temperament: ""
        property int pets: 0
        property int activities: 0
        property string discoveries: ""
        property string journal: "[]"
        property string inventory: ""
        property string lastRare: ""
        // Miso's own musical taste ("dance:2,listen:1"); never user media data.
        property string musicTaste: ""
        // Her own recent activity history ("read:1700000000000,...", last 24 h)
        // for cooldowns and repetition prevention. Only her own ids and times.
        property string recent: ""
        property bool showCaption: true
        property bool reducedMotion: false
    }
    Pet { id: miso; anchors.fill: parent; settings: life; showCaption: life.showCaption }
    readonly property bool roamBlocked: miso.roamBlocked || actions.visible
    // Miso Awareness (optional): fine if the awareness context property is absent.
    readonly property bool haveAwareness: typeof awareness !== "undefined" && awareness !== null
    Connections {
        target: companion
        function onRoamStart(direction) { miso.startRoam(direction) }
        function onRoamStopped() { miso.endRoam() }
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.RightButton
        onClicked: function(mouse) { actions.popup() }
    }
    Rectangle {
        anchors.top: parent.top; anchors.left: parent.left; anchors.margins: 4
        width: 30; height: 28; radius: 8
        color: moveArea.containsMouse ? "#45475a" : "#aa1e1e2e"
        Text { anchors.centerIn: parent; text: "⠿"; color: "#cdd6f4"; font.pixelSize: 18 }
        MouseArea { id: moveArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.SizeAllCursor; onPressed: companion.moveWindow() }
        Controls.ToolTip.visible: moveArea.containsMouse
        Controls.ToolTip.text: "Drag Miso"
    }
    Controls.Menu {
        id: actions
        Controls.MenuItem { text: "Journal"; onTriggered: { miso.treasurePanelOpen = false; miso.journalOpen = !miso.journalOpen; if(miso.journalOpen) miso.refreshJournal() } }
        Controls.MenuItem { text: "Treasures"; onTriggered: { miso.journalOpen = false; miso.treasurePanelOpen = !miso.treasurePanelOpen } }
        Controls.MenuItem { text: "Show activity caption"; checkable: true; checked: life.showCaption; onTriggered: life.showCaption=checked }
        Controls.MenuItem { text: "Reduced motion"; checkable: true; checked: life.reducedMotion; onTriggered: life.reducedMotion=checked }
        Controls.MenuItem { text: "Small"; onTriggered: companion.resizePet(220, 160) }
        Controls.MenuItem { text: "Medium"; onTriggered: companion.resizePet(300, 210) }
        Controls.MenuItem { text: "Large"; onTriggered: companion.resizePet(420, 290) }
        Controls.MenuItem { text: "Keep above other windows"; checkable: true; checked: companion.pinned; onTriggered: companion.setPinned(checked) }
        Controls.MenuItem { text: "Desktop roaming"; checkable: true; checked: companion.roaming; onTriggered: companion.setRoaming(checked) }
        Controls.Menu {
            title: "Awareness"
            Controls.MenuItem { text: "Local time context"; checkable: true; checked: root.haveAwareness ? awareness.timeEnabled : false; enabled: root.haveAwareness; onTriggered: awareness.setTimeEnabled(checked) }
            Controls.MenuItem { text: "Seasons & holidays"; checkable: true; checked: root.haveAwareness ? awareness.seasonEnabled : false; enabled: root.haveAwareness; onTriggered: awareness.setSeasonEnabled(checked) }
            Controls.MenuItem { text: "Media awareness (MPRIS)"; checkable: true; checked: root.haveAwareness ? awareness.mediaEnabled : false; enabled: root.haveAwareness; onTriggered: awareness.setMediaEnabled(checked) }
            Controls.MenuItem { text: "Music genre hints"; checkable: true; checked: root.haveAwareness ? awareness.genreEnabled : false; enabled: root.haveAwareness && awareness.mediaEnabled; onTriggered: awareness.setGenreEnabled(checked) }
        }
        Controls.MenuItem { text: "Click through (restore from tray)"; enabled: companion.trayAvailable; onTriggered: companion.setClickThrough(true) }
        Controls.MenuItem { text: "Hide in tray"; enabled: companion.trayAvailable; onTriggered: companion.hidePet() }
        Controls.MenuItem { text: "Quit Miso"; onTriggered: companion.quitPet() }
    }
}
