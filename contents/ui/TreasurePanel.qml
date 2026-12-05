// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls as Controls
import "Treasures.js" as Treasures

Rectangle {
    id: panel
    anchors.fill: parent
    anchors.margins: 4
    radius: 12
    color: "#ee1e1e2e"
    border.color: "#45475a"
    clip: true

    property string inventory: ""
    signal closeRequested()
    signal favoriteToggled(string itemId)

    readonly property var treasureItems: Treasures.items(inventory)
    readonly property int treasureCount: treasureItems.length

    function discoveryDate(ms) {
        var value = Number(ms);
        if (!value) return "Found on a little adventure"
        var date = new Date(value)
        if (isNaN(date.getTime())) return "Found on a little adventure"
        return date.toLocaleDateString()
    }

    Column {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 6

        Item {
            width: parent.width
            height: 22

            Text {
                id: title
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                text: "Miso's treasures"
                color: "#89b4fa"
                font.bold: true
                font.pixelSize: 14
            }
            Text {
                anchors.left: title.right
                anchors.leftMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                text: panel.treasureCount + " kept"
                color: "#a6adc8"
                font.pixelSize: 11
            }
            Controls.ToolButton {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                width: 24
                height: 24
                text: "×"
                font.pixelSize: 14
                onClicked: panel.closeRequested()
                Accessible.name: "Close treasures"
            }
        }

        Rectangle {
            width: parent.width
            height: 1
            color: "#45475a"
        }

        Item {
            width: parent.width
            height: Math.max(0, parent.height - 36)

            GridView {
                id: grid
                anchors.fill: parent
                clip: true
                visible: panel.treasureCount > 0
                cellWidth: width >= 250 ? Math.floor(width / 2) : width
                cellHeight: 74
                model: panel.treasureItems

                delegate: Rectangle {
                    required property var modelData
                    width: grid.cellWidth - 4
                    height: grid.cellHeight - 4
                    radius: 8
                    color: "#2a2a3a"
                    border.color: "#313244"

                    Image {
                        anchors.left: parent.left
                        anchors.leftMargin: 6
                        anchors.verticalCenter: parent.verticalCenter
                        width: 44
                        height: 44
                        source: "../images/" + modelData.art
                        fillMode: Image.PreserveAspectFit
                    }

                    Column {
                        anchors.left: parent.left
                        anchors.leftMargin: 56
                        anchors.right: star.left
                        anchors.rightMargin: 2
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 1

                        Text {
                            width: parent.width
                            text: modelData.name
                            color: "#cdd6f4"
                            font.pixelSize: 11
                            elide: Text.ElideRight
                        }
                        Text {
                            width: parent.width
                            text: panel.discoveryDate(modelData.acquiredAt)
                            color: "#a6adc8"
                            font.pixelSize: 9
                            elide: Text.ElideRight
                        }
                        Text {
                            visible: modelData.uses > 0
                            text: "used " + modelData.uses + " times"
                            color: "#94e2d5"
                            font.pixelSize: 9
                        }
                    }

                    Controls.ToolButton {
                        id: star
                        anchors.right: parent.right
                        anchors.top: parent.top
                        width: 24
                        height: 24
                        text: modelData.favorite ? "★" : "☆"
                        font.pixelSize: 13
                        onClicked: panel.favoriteToggled(modelData.id)
                        Accessible.name: (modelData.favorite ? "Remove " : "Add ")
                            + "favorite " + modelData.name
                    }
                }
            }

            Column {
                anchors.centerIn: parent
                width: Math.min(parent.width, 230)
                spacing: 5
                visible: panel.treasureCount === 0

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "No treasures yet"
                    color: "#cdd6f4"
                    font.bold: true
                    font.pixelSize: 12
                }
                Text {
                    width: parent.width
                    text: "Miso finds little things as she lives her quiet life."
                    color: "#a6adc8"
                    font.pixelSize: 10
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                }
            }
        }
    }
}
