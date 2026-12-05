// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls as Controls
import "Life.js" as Life

Item {
    id: pet
    property var settings
    property string activity: "idle"
    property string expression: "idle"
    property string activityTitle: "Watching the world"
    property real positionFraction: 0.5
    property bool ready: false
    property bool completed: false
    property bool journalOpen: false
    property bool showingHeart: false
    property bool interacting: false
    property bool showCaption: true
    property var sequence: []
    property int beatIndex: -1
    property string propName: ""
    property string motion: "rest"
    property bool step: false
    readonly property bool walking: motion === "walk"
    readonly property string faceSource: walking && !showingHeart && (expression === "left" || expression === "right") ? expression + (step ? "-step1" : "-step2") : (showingHeart ? "happy" : expression)
    readonly property real spriteWidth: Math.min(260, width * 0.64, height * 0.70)
    readonly property bool sleeping: expression === "sleep"
    readonly property bool hasProp: propName !== ""
    readonly property string temperament: settings ? settings.temperament : ""
    property var entries: []

    function refreshJournal() {
        try { entries = JSON.parse(settings.journal); if (!Array.isArray(entries)) entries=[] }
        catch(e) { entries=[] }
    }
    function initialize() {
        if (!completed || !settings || ready) return
        if (!settings.birth) settings.birth = String(Date.now())
        if (!settings.temperament) settings.temperament = ["Curious","Cozy","Adventurous"][Math.floor(Math.random()*3)]
        refreshJournal()
        ready = true
        if (visible) routine.start()
    }
    Component.onCompleted: { completed=true; initialize() }
    onSettingsChanged: initialize()
    function nextActivity() {
        if (!ready || interacting || showingHeart || journalOpen) { routine.interval=4000; routine.restart(); return }
        let now = Date.now()
        let choice = Life.choose(Math.random, new Date().getHours(), temperament, settings.lastRare, now, activity)
        activity = choice.id
        sequence = Life.story(activity, Math.random)
        beatIndex = -1
        settings.activities = settings.activities + 1
        let old = settings.discoveries
        settings.discoveries = Life.discover(old, activity)
        if (activity === "visitor") settings.lastRare = String(now)
        if (settings.discoveries !== old || activity === "visitor") {
            settings.journal = Life.appendJournal(settings.journal, choice.title, now)
            refreshJournal()
        }
        advanceBeat()
    }
    function advanceBeat() {
        if (journalOpen || showingHeart) { routine.interval=2000; routine.restart(); return }
        beatIndex++
        if (beatIndex >= sequence.length) { sequence=[]; nextActivity(); return }
        let b=sequence[beatIndex]
        activityTitle=b.title; expression=b.face; propName=b.prop; motion=b.action
        if (walking) {
            let target=positionFraction < 0.5 ? 0.70 : 0.30
            expression=target < positionFraction ? "left" : "right"
            positionFraction=target
        } else if (hasProp && activity !== "butterfly") positionFraction=0.43
        routine.interval=b.seconds*1000
        routine.restart()
    }
    function tick() {
        if (sequence.length) advanceBeat(); else nextActivity()
    }
    function petMiso() {
        if (!ready) return
        settings.pets = settings.pets + 1
        if (sleeping) { sequence=[]; motion="rest"; propName=""; activity="idle"; expression="idle"; activityTitle="Just woke up"; routine.interval=12000; routine.restart() }
        showingHeart=true
        heartTimer.restart()
    }
    Timer { id: routine; interval: 5000; repeat: false; running: false; onTriggered: if(pet.visible) pet.tick() }
    onVisibleChanged: { if(ready) { if(visible) routine.restart(); else routine.stop() } }
    Timer { id: heartTimer; interval: 1800; onTriggered: pet.showingHeart=false }
    Timer { interval: 180; repeat: true; running: pet.visible && !pet.journalOpen && pet.walking && !pet.showingHeart; onTriggered: pet.step=!pet.step }
    Timer { id: blinkTimer; interval: 4300; repeat: true; running: pet.visible && !pet.sleeping && !pet.journalOpen
        onTriggered: if (pet.expression === "idle" && !pet.showingHeart) { pet.expression="blink"; blinkEnd.restart() }
    }
    Timer { id: blinkEnd; interval: 150; onTriggered: if(pet.expression === "blink") pet.expression="idle" }
    Item {
        id: stage
        anchors.fill: parent
        visible: !pet.journalOpen
        Item {
            id: body
            width: pet.spriteWidth; height: width*0.9
            x: Math.max(0,Math.min(pet.width-width,pet.positionFraction*pet.width-width/2))
            y: stage.height-height-(pet.showCaption ? 25 : 5)
            Behavior on x { NumberAnimation { duration: pet.walking ? 2600 : 700; easing.type: Easing.InOutQuad } }
            Image { anchors.fill: parent; source: "../images/"+pet.faceSource+".svg"; fillMode: Image.PreserveAspectFit; transform: [Translate {id:bob; y:0}, Scale {origin.x:body.width/2; origin.y:body.height*0.85; xScale:pet.motion === "stretch" ? 1.12 : 1; yScale:pet.motion === "stretch" ? 0.89 : 1; Behavior on xScale { NumberAnimation {duration:450} } Behavior on yScale { NumberAnimation {duration:450} }}, Rotation {origin.x:body.width/2; origin.y:body.height*0.85; angle:pet.motion === "peek" ? 7 : 0; Behavior on angle { NumberAnimation {duration:400} }}] }
            SequentialAnimation { running: stage.visible && pet.visible && !pet.sleeping; loops: Animation.Infinite
                NumberAnimation { target:bob; property:"y"; to:pet.motion === "hop" ? -10 : -2; duration:pet.motion === "hop" ? 320 : 1100; easing.type:Easing.InOutSine }
                NumberAnimation { target:bob; property:"y"; to:0; duration:pet.motion === "hop" ? 320 : 1100; easing.type:Easing.InOutSine }
                onStopped: bob.y=0
            }
            MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: pet.interacting=true; onExited: pet.interacting=false; onClicked: pet.petMiso() }
            Text { anchors.top: parent.top; anchors.right: parent.right; text: pet.showingHeart ? "♡" : (pet.sleeping ? "z z" : ""); color:"#f5c2e7"; font.pixelSize:Math.max(12,body.width*0.16) }
        }
        Image {
            id: prop
            visible: pet.hasProp
            source: visible ? "../images/prop-"+pet.propName+".svg" : ""
            width: body.width*0.57; height: width*0.9; fillMode: Image.PreserveAspectFit
            x: Math.min(stage.width-width,body.x+(pet.activity==="read" || pet.activity==="box" ? body.width*0.24 : body.width*0.72))
            y: pet.activity==="butterfly" ? Math.max(0,body.y-8) : body.y+body.height-height+2
            transform: Translate { id: propBob; y:0 }
            SequentialAnimation { running: pet.visible && stage.visible && pet.propName==="butterfly"; loops: Animation.Infinite
                NumberAnimation { target:propBob; property:"y"; to:-9; duration:1200; easing.type:Easing.InOutSine }
                NumberAnimation { target:propBob; property:"y"; to:0; duration:1200; easing.type:Easing.InOutSine }
                onStopped: propBob.y=0
            }
        }
        Text { visible:pet.showCaption; anchors.bottom:parent.bottom; anchors.horizontalCenter:parent.horizontalCenter; width:parent.width-12; horizontalAlignment:Text.AlignHCenter; elide:Text.ElideRight; text:pet.activityTitle; font.pixelSize:11; color:"#cdd6f4"; style:Text.Outline; styleColor:"#313244" }
    }
    Rectangle {
        anchors.fill: parent; anchors.margins: 4; radius:12; color:"#ee1e1e2e"; border.color:"#45475a"; visible:pet.journalOpen
        Column {
            anchors.fill:parent; anchors.margins:10; spacing:5
            Text { text:"Miso's journal"; color:"#89b4fa"; font.bold:true; font.pixelSize:14 }
            Text { width:parent.width; elide:Text.ElideRight; text:pet.temperament+"  ·  "+(pet.settings ? pet.settings.pets : 0)+" pets"; color:"#cdd6f4"; font.pixelSize:11 }
            Text { text:(pet.settings && pet.settings.discoveries ? pet.settings.discoveries.split(",").length : 0)+" / 9 discoveries"; color:"#94e2d5"; font.pixelSize:11 }
            ListView { width:parent.width; height:Math.max(0,parent.height-67); clip:true; spacing:3; model:pet.entries
                delegate: Text { required property var modelData; width:ListView.view.width; text:"✦  "+modelData.title; elide:Text.ElideRight; color:"#cdd6f4"; font.pixelSize:11 }
            }
        }
    }
    Controls.ToolButton { anchors.top:parent.top; anchors.right:parent.right; text:pet.journalOpen ? "×" : "☷"; Accessible.name:pet.journalOpen ? "Close journal" : "Open Miso journal"; onClicked: {pet.journalOpen=!pet.journalOpen; if(pet.journalOpen) pet.refreshJournal()} }
}
