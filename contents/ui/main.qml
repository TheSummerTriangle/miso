// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore

PlasmoidItem {
    id: root
    width: 300
    height: 210
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    readonly property var petSettings: Plasmoid.configuration
    preferredRepresentation: fullRepresentation
    fullRepresentation: Pet {
        Layout.minimumWidth: 140
        Layout.minimumHeight: 120
        settings: root.petSettings
    }
}
