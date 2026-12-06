// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls as Controls
import "Life.js" as Life
import "Motion.js" as Motion
import "Treasures.js" as Treasures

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
    property bool treasurePanelOpen: false
    property bool showingHeart: false
    property bool interacting: false
    property bool showCaption: true
    property var sequence: []
    property int beatIndex: -1
    property string propName: ""
    property string motion: "rest"
    property bool blinking: false
    property int facing: 1
    property bool roamingActive: false
    property bool reducedMotion: settings ? settings.reducedMotion : false
    readonly property bool walking: motion === "walk"
    readonly property bool roamBlocked: sleeping || hasProp || journalOpen || treasurePanelOpen || showingHeart || interacting || walking || motion === "dance" || roamingActive || reducedMotion
    readonly property string faceSource: showingHeart ? "happy" : blinking && !sleeping ? "blink" : expression
    readonly property real spriteWidth: Math.min(260, width * 0.64, height * 0.70)
    readonly property bool sleeping: expression === "sleep"
    readonly property bool hasProp: propName !== ""
    readonly property string temperament: settings ? settings.temperament : ""
    property var entries: []

    function refreshJournal() {
        try { entries = JSON.parse(settings.journal); if (!Array.isArray(entries)) entries=[] }
        catch(e) { entries=[] }
    }
    function ownedTreasures() {
        return Treasures.owned(settings ? settings.inventory : "")
    }
    function recordTreasureUse(activityId) {
        if (!settings) return
        let owned = ownedTreasures()
        for (let i=0;i<Treasures.CATALOG.length;i++) {
            let entry = Treasures.CATALOG[i]
            if (entry.event === activityId && owned.indexOf(entry.id) >= 0) {
                settings.inventory = Treasures.recordUse(settings.inventory, entry.id)
                break
            }
        }
    }
    // Award only when the reward beat is actually reached. Closing the app or
    // opening the journal pauses the story before this point, so nothing is
    // granted for an activity Miso did not complete.
    function claimReward(beat, now) {
        if (!settings || !beat || !beat.reward) return
        let id = Life.rewardFor(beat, Math.random)
        if (!id) return
        let result = Treasures.acquire(settings.inventory, id, now)
        if (!result.acquired) return
        settings.inventory = result.serialized
        let meta = Treasures.item(id)
        let name = meta ? meta.name : "little treasure"
        settings.journal = Life.appendJournal(settings.journal, "Found a " + name, now)
        refreshJournal()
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
        if (!ready || interacting || showingHeart || journalOpen || treasurePanelOpen) { routine.interval=4000; routine.restart(); return }
        let now = Date.now()
        let owned = ownedTreasures()
        let ctx = (typeof awareness === "undefined" || !awareness) ? null : awareness.snapshot()
        let choice = Life.choose(Math.random, new Date().getHours(), temperament, settings.lastRare, now, activity, owned, ctx, settings.musicTaste)
        activity = choice.id
        sequence = Life.story(activity, Math.random)
        beatIndex = -1
        recordTreasureUse(activity)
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
        if (journalOpen || treasurePanelOpen || showingHeart) { routine.interval=2000; routine.restart(); return }
        beatIndex++
        if (beatIndex >= sequence.length) { sequence=[]; nextActivity(); return }
        let b=sequence[beatIndex]
        activityTitle=b.title; blinking=false; expression=b.face; propName=b.prop; motion=b.action
        claimReward(b, Date.now())
        // Musical taste is kept only when the activity actually finishes, like
        // treasure rewards. It stores only her own bounded activity counts.
        if ((activity === "dance" || activity === "listen") && beatIndex === sequence.length-1)
            settings.musicTaste = Life.recordTaste(settings.musicTaste, activity)
        if (walking) {
            let target=positionFraction < 0.5 ? 0.70 : 0.30
            facing=target < positionFraction ? -1 : 1
            expression=facing < 0 ? "left" : "right"
            positionFraction=target
        } // Keep the current location between seated scenes.
        routine.interval=b.seconds*1000
        routine.restart()
    }
    function tick() {
        if (roamingActive) { routine.interval=1500; routine.restart(); return }
        if (sequence.length) advanceBeat(); else nextActivity()
    }
    function startRoam(direction) {
        if (roamBlocked) return
        roamingActive = true
        routine.stop()
        facing = direction
        expression = direction < 0 ? "left" : "right"
        motion = "walk"
        activityTitle = direction < 0 ? "Wandering left" : "Wandering right"
    }
    function endRoam() {
        if (!roamingActive) return
        roamingActive = false
        if (motion === "walk") { motion = "rest"; expression = "idle"; activityTitle = "Watching the world" }
        routine.interval = 6000; routine.restart()
    }
    function petMiso() {
        if (!ready) return
        settings.pets = settings.pets + 1
        if (sleeping) { blinking=false; sequence=[]; motion="rest"; propName=""; activity="idle"; expression="idle"; activityTitle="Just woke up"; routine.interval=12000; routine.restart() }
        showingHeart=true
        heartTimer.restart()
    }
    Timer { id: routine; interval: 5000; repeat: false; running: false; onTriggered: if(pet.visible) pet.tick() }
    onVisibleChanged: { if(ready) { if(visible) routine.restart(); else routine.stop() } }
    Timer { id: heartTimer; interval: 1800; onTriggered: pet.showingHeart=false }
    // Natural, irregular blinking: gaps jitter between ~2.4 and ~6.6 s with
    // the occasional quick follow-up, holds vary, and about one blink in five
    // arrives as a double blink. The randomness is purely visual (Math.random
    // only reaches Motion's blink scheduler here) — it never touches Life.js,
    // settings or roaming, so deterministic tests are unaffected.
    property int pendingDoubles: 1
    property bool doubleNext: false
    function beginBlink() {
        let plan = Motion.blinkPlan(Math.random)
        pet.pendingDoubles = plan.doubles
        pet.doubleNext = false
        blinkEnd.interval = plan.hold
        pet.blinking = true
        blinkEnd.restart()
    }
    function endBlink() {
        if (pet.pendingDoubles > 1 && !pet.walking && !pet.showingHeart && !pet.reducedMotion) {
            pet.pendingDoubles = 1
            pet.doubleNext = true   // second blink keeps its own short hold
            blinkStart.interval = 110 + Math.random() * 90
            blinkStart.restart()
            return
        }
        pet.pendingDoubles = 1
        pet.doubleNext = false
        blinkStart.interval = Motion.blinkGap(Math.random)
        blinkStart.restart()
    }
    Timer { id: blinkStart; interval: 2600; repeat: false
        running: pet.visible && !pet.sleeping && !pet.journalOpen && !pet.treasurePanelOpen
        onTriggered: {
            if (pet.walking || pet.showingHeart || pet.reducedMotion) {
                blinkStart.interval = Motion.blinkGap(Math.random); blinkStart.restart()
            } else if (pet.doubleNext) {
                pet.doubleNext = false
                blinkEnd.interval = Motion.blinkHold(Math.random)
                pet.blinking = true
                blinkEnd.restart()
            } else pet.beginBlink()
        }
    }
    Timer { id: blinkEnd; interval: 150; onTriggered: { pet.blinking = false; pet.endBlink() } }
    Item {
        id: stage
        anchors.fill: parent
        visible: !pet.journalOpen && !pet.treasurePanelOpen
        Item {
            id: body
            width: pet.spriteWidth; height: width*0.9
            x: Math.max(0,Math.min(pet.width-width,pet.positionFraction*pet.width-width/2))
            y: stage.height-height-(pet.showCaption ? 25 : 5)
            Behavior on x {
                enabled: !pet.reducedMotion
                NumberAnimation { id: travel; duration: pet.walking ? 2600 : 350; easing.type: Easing.InOutSine }
            }
            MisoRig {
                anchors.fill:parent
                face:pet.faceSource
                pose:pet.showingHeart ? "rest" : pet.motion
                direction:pet.facing
                moving:(pet.walking && travel.running || pet.roamingActive) && !pet.showingHeart
                animated:pet.visible && stage.visible && !pet.reducedMotion
                petting:pet.showingHeart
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
            SequentialAnimation { running: pet.visible && stage.visible && !pet.reducedMotion && pet.propName==="butterfly"; loops: Animation.Infinite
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
            Text { text:(pet.settings && pet.settings.discoveries ? pet.settings.discoveries.split(",").length : 0)+" / "+Life.events.length+" discoveries"; color:"#94e2d5"; font.pixelSize:11 }
            ListView { width:parent.width; height:Math.max(0,parent.height-67); clip:true; spacing:3; model:pet.entries
                delegate: Text { required property var modelData; width:ListView.view.width; text:"✦  "+modelData.title; elide:Text.ElideRight; color:"#cdd6f4"; font.pixelSize:11 }
            }
        }
    }
    TreasurePanel {
        id: treasurePanel
        anchors.fill: parent
        visible: pet.treasurePanelOpen
        inventory: pet.settings ? pet.settings.inventory : ""
        onCloseRequested: pet.treasurePanelOpen = false
        onFavoriteToggled: function(itemId) {
            if (pet.settings) pet.settings.inventory = Treasures.toggleFavorite(pet.settings.inventory, itemId)
        }
    }
    Controls.ToolButton { visible: !pet.treasurePanelOpen; anchors.top:parent.top; anchors.right:parent.right; text:pet.journalOpen ? "×" : "☷"; Accessible.name:pet.journalOpen ? "Close journal" : "Open Miso journal"; onClicked: {pet.treasurePanelOpen=false; pet.journalOpen=!pet.journalOpen; if(pet.journalOpen) pet.refreshJournal()} }
}
