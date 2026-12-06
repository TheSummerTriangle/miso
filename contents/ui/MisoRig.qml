// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick

Item {
    id: rig
    property string face: "idle"
    property string pose: "rest"
    property bool moving: false
    property bool animated: true
    property int direction: 1
    property real phase: 0
    property real breath: 0
    property real wag: 0
    readonly property bool sleeping: pose === "curl"
    readonly property bool seated: pose === "sit"
    readonly property bool stretching: pose === "stretch"
    readonly property bool dancing: pose === "dance"
    readonly property real stride: moving ? Math.sin(phase * Math.PI * 2) : 0
    readonly property real lift: moving ? -Math.abs(stride)*2.4 : 0
    readonly property real jump: pose === "hop" ? -Math.abs(Math.sin(phase * Math.PI))*9 : 0
    // Gentle dance: a soft bounce and a side-to-side sway on the beat.
    readonly property real danceStep: dancing ? Math.sin(phase * Math.PI * 2) : 0
    readonly property real bob: dancing ? -Math.abs(Math.sin(phase * Math.PI * 2))*4 : 0
    readonly property real headDrop: sleeping ? 20 : seated ? 8 : stretching ? 15 : 0
    readonly property real torsoDrop: sleeping ? 13 : seated ? 4 : stretching ? 9 : 0
    readonly property real lean: sleeping ? -13 : stretching ? -12 : pose === "peek" ? 8 : moving ? direction*3 : 0
    NumberAnimation on phase { from:0; to:1; duration:800; loops:Animation.Infinite; running:rig.animated && (rig.moving || rig.pose === "hop" || rig.dancing); onStopped:rig.phase=0 }
    SequentialAnimation on breath {
        running:rig.animated; loops:Animation.Infinite
        NumberAnimation { to:1; duration:1500; easing.type:Easing.InOutSine }
        NumberAnimation { to:0; duration:1500; easing.type:Easing.InOutSine }
        onStopped:rig.breath=0
    }
    SequentialAnimation on wag {
        running:rig.animated && !rig.sleeping; loops:Animation.Infinite
        NumberAnimation { to:9; duration:900; easing.type:Easing.InOutSine }
        NumberAnimation { to:-6; duration:1300; easing.type:Easing.InOutSine }
        NumberAnimation { to:0; duration:700; easing.type:Easing.InOutSine }
        onStopped:rig.wag=0
    }
    Item {
        width:160; height:144; anchors.centerIn:parent
        scale:Math.min(rig.width/160,rig.height/144)
        Image { anchors.fill:parent; source:"../images/rig/shadow.svg"; opacity:(rig.jump+rig.bob) < -2 ? 0.65 : 1 }
        Image {
            anchors.fill:parent; source:"../images/rig/tail.svg"
            transform: [Translate { y:rig.torsoDrop*0.5+rig.lift+rig.jump+rig.bob }, Rotation { origin.x:105; origin.y:109; angle:rig.sleeping ? 19 : rig.wag; Behavior on angle { enabled:rig.animated; NumberAnimation { duration:180 } } }]
        }
        Image {
            anchors.fill:parent; source:"../images/rig/torso.svg"
            transform: [Scale { origin.x:75; origin.y:123.5; xScale:rig.sleeping ? 1.15 : rig.stretching ? 1.12 : 1; yScale:rig.sleeping ? 0.72 : rig.stretching ? 0.82 : 1; Behavior on xScale {enabled:rig.animated; NumberAnimation {duration:350}} Behavior on yScale {enabled:rig.animated; NumberAnimation {duration:350}} }, Translate { y:rig.lift+rig.jump+rig.bob-rig.breath*0.7 }]
        }
        Image {
            anchors.fill:parent; source:"../images/rig/paw-left.svg"
            transform:Translate { x:rig.stride*6*rig.direction-(rig.stretching ? 10 : 0)+rig.danceStep*5+(rig.sleeping ? 6 : 0); y:-Math.max(0,rig.stride)*7-Math.max(0,rig.danceStep)*4+rig.jump+rig.bob+(rig.sleeping ? 2 : 0) }
        }
        Image {
            anchors.fill:parent; source:"../images/rig/paw-right.svg"
            transform:Translate { x:-rig.stride*6*rig.direction+(rig.stretching ? 5 : 0)-rig.danceStep*5-(rig.sleeping ? 6 : 0); y:-Math.max(0,-rig.stride)*7-Math.max(0,-rig.danceStep)*4+rig.jump+rig.bob+(rig.sleeping ? 2 : 0) }
        }
        Item {
            id: headAssembly
            anchors.fill:parent
            property real drop:rig.headDrop
            property real tilt:rig.lean
            Behavior on drop {enabled:rig.animated; NumberAnimation {duration:420; easing.type:Easing.InOutSine}}
            Behavior on tilt {enabled:rig.animated; NumberAnimation {duration:420; easing.type:Easing.InOutSine}}
            transform:[Rotation {origin.x:72; origin.y:92; angle:headAssembly.tilt}, Rotation {origin.x:72; origin.y:92; angle:rig.danceStep*6}, Translate {y:headAssembly.drop+rig.lift+rig.jump+rig.bob-rig.breath*1.4}]
            // Keep all expressions loaded so a blink never flashes a blank frame.
            Repeater {
                model:["idle","blink","curious","happy","sleep","left","right"]
                Image { required property string modelData; anchors.fill:parent; source:"../images/rig/head-"+modelData+".svg"; visible:rig.face===modelData }
            }
            Image { anchors.fill:parent; source:"../images/rig/scarf-tip.svg"; transform:Rotation {origin.x:95; origin.y:101.5; angle:rig.sleeping ? 15 : rig.moving ? rig.direction*(9+rig.stride*6) : rig.wag*0.4} }
            Image { anchors.fill:parent; source:"../images/rig/scarf.svg" }
        }
    }
}
