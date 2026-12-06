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
    // Expression personality: a microbehaviour can wear a face for a while,
    // and every face swap lands at a blink boundary so it blends, never snaps.
    property string expressionOverride: ""
    property string expressionPending: ""
    property bool revertPending: false
    readonly property string baseFace: expressionOverride !== "" ? expressionOverride : expression
    // The half-lid blend stage exists only for these resting-face expressions.
    readonly property bool blinkHalfOk: ["idle","curious","content","playful","sleepy","surprised","annoyed"].indexOf(baseFace) >= 0
    // Restrained gaze (-1..1) and which side the cursor was last seen on.
    property real gaze: 0
    property real cursorSide: 0
    property real lastPetAt: 0
    readonly property string faceSource: showingHeart ? "happy"
        : blinking && !sleeping ? (blinkHalf && blinkHalfOk ? baseFace + "-half" : "blink")
        : Motion.gazeFace(baseFace, gaze)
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
        let choice = Life.choose(Math.random, new Date().getHours(), temperament, settings.lastRare, now, activity, owned, ctx, settings.musicTaste, settings.recent)
        activity = choice.id
        sequence = Life.story(activity, Math.random)
        beatIndex = -1
        // Her own bounded activity history (id:time, last 24 h) feeds the
        // cooldown and repetition-prevention side of selection. It stores
        // only her own activity ids — nothing about the user.
        settings.recent = Life.recordRecent(settings.recent, choice.id, now)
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
        activityTitle=b.title; blinking=false; blinkHalf=false
        // Story beats outrank microbehaviour expressions.
        expressionOverride=""; expressionPending=""; revertPending=false
        expression=b.face; propName=b.prop; motion=b.action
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
    // A story interrupted before its final beat must not leave props or a
    // funny pose behind: everything returns to a plain settle. Story endings
    // themselves always finish on an empty-prop beat, so a completed activity
    // puts its things away on its own.
    function clearStory() {
        sequence = []
        beatIndex = -1
        propName = ""
        if (motion !== "walk") motion = "rest"
    }
    function petMiso() {
        if (!ready) return
        settings.pets = settings.pets + 1
        if (sleeping) {
            blinking=false; blinkHalf=false
            clearStory()
            expression="idle"; expressionOverride=""; expressionPending=""; revertPending=false
            activity="idle"; activityTitle="Just woke up"
            routine.interval=12000; routine.restart()
        }
        showingHeart=true
        heartTimer.restart()
        // She recognises being petted: shortly after the heart she settles
        // into a content face, worn until the moment passes.
        pet.lastPetAt = Date.now()
        if (!pet.reducedMotion) {
            pet.expressionPending = "content"
            petContentRevert.restart()
        }
    }
    Timer { id: heartTimer; interval: 1800; onTriggered: pet.showingHeart=false }
    Timer { id: petContentRevert; interval: 7000; onTriggered: { if (pet.expressionPending === "content" || pet.expressionOverride === "content") pet.revertPending = true } }
    Timer { id: routine; interval: 5000; repeat: false; running: false; onTriggered: if(pet.visible) pet.tick() }
    onVisibleChanged: { if(ready) { if(visible) routine.restart(); else routine.stop() } }
    // Natural, irregular blinking: gaps jitter between ~2.4 and ~6.6 s with
    // the occasional quick follow-up, holds vary, and about one blink in five
    // arrives as a double blink. Comfortable moments (petting, content, a
    // daydream) occasionally bloom into a three-stage slow blink: half-lid,
    // gently shut, half-lid on the way open. The randomness is purely visual
    // (Math.random only reaches Motion's blink scheduler here) — it never
    // touches Life.js, settings or roaming, so deterministic tests unaffected.
    property int pendingDoubles: 1
    property bool doubleNext: false
    property bool blinkHalf: false
    property int blinkPhase: 0   // 0 open, 1 half-in, 2 shut, 3 half-out
    property bool slowNext: false
    property int slowHoldMs: 300
    property int slowOpenMs: 320
    function commitExpression() {
        // Face swaps blend at blink boundaries rather than snapping mid-stare.
        if (pet.expressionPending !== "") { pet.expressionOverride = pet.expressionPending; pet.expressionPending = "" }
        else if (pet.revertPending) { pet.expressionOverride = ""; pet.revertPending = false }
    }
    function beginBlink() {
        commitExpression()
        let plan = Motion.blinkPlan(Math.random)
        pet.pendingDoubles = plan.doubles
        pet.doubleNext = false
        let pettedRecently = Date.now() - pet.lastPetAt < 25000
        if (!pet.reducedMotion && Math.random() < Motion.slowBlinkChance(pet.interacting, pettedRecently, pet.baseFace)) {
            let slow = Motion.slowBlinkPlan(Math.random)
            pet.slowHoldMs = slow.hold
            pet.slowOpenMs = slow.open
            pet.slowNext = true
            pet.blinkPhase = 1
            pet.blinkHalf = true
            pet.blinking = true
            blinkStage.interval = slow.half
            blinkStage.restart()
            return
        }
        blinkEnd.interval = plan.hold
        pet.blinking = true
        blinkEnd.restart()
    }
    function endBlink() {
        if (pet.slowNext) {
            pet.slowNext = false
            pet.pendingDoubles = 1
            pet.doubleNext = false
            pet.blinkPhase = 3
            pet.blinkHalf = true
            blinkStage.interval = pet.slowOpenMs
            blinkStage.restart()
            return
        }
        pet.blinkPhase = 0
        pet.blinkHalf = false
        if (pet.pendingDoubles > 1 && !pet.walking && !pet.showingHeart && !pet.reducedMotion) {
            pet.pendingDoubles = 1
            pet.doubleNext = true   // second blink keeps its own short hold
            blinkStart.interval = 110 + Math.random() * 90
            blinkStart.restart()
            return
        }
        pet.pendingDoubles = 1
        pet.doubleNext = false
        blinkStart.interval = Motion.blinkGap(Math.random) * Motion.expressionBlinkGap(pet.baseFace)
        blinkStart.restart()
    }
    Timer { id: blinkStart; interval: 2600; repeat: false
        running: pet.visible && !pet.sleeping && !pet.journalOpen && !pet.treasurePanelOpen
        onTriggered: {
            if (pet.walking || pet.showingHeart || pet.reducedMotion) {
                blinkStart.interval = Motion.blinkGap(Math.random); blinkStart.restart()
            } else if (pet.doubleNext) {
                pet.doubleNext = false
                commitExpression()
                blinkEnd.interval = Motion.blinkHold(Math.random)
                pet.blinking = true
                blinkEnd.restart()
            } else pet.beginBlink()
        }
    }
    Timer { id: blinkEnd; interval: 150; onTriggered: { pet.blinking = false; pet.endBlink() } }
    Timer { id: blinkStage
        interval: 260
        onTriggered: {
            if (pet.blinkPhase === 1) {
                pet.blinkPhase = 2
                pet.blinkHalf = false
                blinkEnd.interval = pet.slowHoldMs
                blinkEnd.restart()
            } else if (pet.blinkPhase === 3) {
                pet.blinkPhase = 0
                pet.blinkHalf = false
                pet.blinking = false
                pet.endBlink()
            }
        }
    }
    // Restrained gaze: she glances at the cursor now and then, holds briefly
    // and disengages on her own — never tracks it continuously. Bounds and
    // cooldowns live in Motion.gazePlan; this only schedules the moments.
    Timer { id: gazeTimer; interval: 9000; repeat: false
        running: pet.visible && !pet.reducedMotion
        onTriggered: {
            let plan = Motion.gazePlan(Math.random, {
                reduced: pet.reducedMotion, sleeping: pet.sleeping,
                walking: pet.walking || pet.roamingActive,
                near: pet.interacting, side: pet.cursorSide,
                gain: Motion.expressionGaze(pet.baseFace)
            })
            if (!plan) { gazeTimer.interval = 4000; gazeTimer.restart(); return }
            pet.gaze = plan.target
            gazeRelease.interval = plan.hold
            gazeRelease.restart()
            gazeTimer.interval = plan.next
            gazeTimer.restart()
        }
    }
    Timer { id: gazeRelease; interval: 1500; onTriggered: pet.gaze = 0 }
    // Autonomous microbehaviours: small, infrequent, and gated by quiet
    // periods. Every kind rides existing rig motion — no new animation.
    property string microKind: ""
    Timer { id: microTimer; interval: 18000; repeat: false
        running: pet.visible && !pet.journalOpen && !pet.treasurePanelOpen
        onTriggered: pet.runMicro()
    }
    Timer { id: microRelease; interval: 2000; onTriggered: pet.releaseMicro() }
    function releaseMicro() {
        if (pet.microKind === "tilt" || pet.microKind === "nuzzle") rig.tiltExtra = 0
        else if (pet.microKind === "stretch") { if (pet.motion === "stretch") pet.motion = "rest" }
        else if (pet.microKind === "daydream") { if (pet.expressionOverride === "sleepy" || pet.expressionPending === "sleepy") pet.revertPending = true }
        else if (pet.microKind === "content") { if (pet.expressionOverride === "content" || pet.expressionPending === "content") pet.revertPending = true }
        pet.microKind = ""
    }
    function runMicro() {
        let hour = new Date().getHours()
        let plan = Motion.microPlan(Math.random, {
            temperament: pet.temperament,
            reduced: pet.reducedMotion,
            sleeping: pet.sleeping,
            menuOpen: pet.journalOpen || pet.treasurePanelOpen,
            walking: pet.walking || pet.roamingActive,
            hasProp: pet.hasProp,
            pose: pet.motion,
            interacting: pet.interacting,
            pettedRecently: Date.now() - pet.lastPetAt < 25000,
            night: hour >= 22 || hour < 6
        })
        microTimer.interval = plan ? Motion.microCooldown(Math.random, 1) : 8000
        microTimer.restart()
        if (!plan) return
        if (plan.kind === "tilt") {
            rig.tiltExtra = plan.side * plan.angle
            pet.microKind = "tilt"; microRelease.interval = plan.ms
        } else if (plan.kind === "flick") {
            rig.flickEar(plan.side)
        } else if (plan.kind === "slowblink") {
            if (!pet.blinking) pet.beginBlink()
        } else if (plan.kind === "stretch") {
            if (pet.motion !== "rest") return
            pet.motion = "stretch"
            pet.microKind = "stretch"; microRelease.interval = plan.ms
        } else if (plan.kind === "daydream") {
            pet.expressionPending = "sleepy"
            pet.microKind = "daydream"; microRelease.interval = plan.ms
        } else if (plan.kind === "nuzzle") {
            pet.expressionPending = "affectionate"
            rig.tiltExtra = plan.side * 4
            pet.microKind = "nuzzle"; microRelease.interval = plan.ms
        }
        microRelease.restart()
    }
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
                id: rig
                anchors.fill:parent
                face:pet.faceSource
                expression:pet.baseFace
                gaze:pet.gaze
                pose:pet.showingHeart ? "rest" : pet.motion
                direction:pet.facing
                moving:(pet.walking && travel.running || pet.roamingActive) && !pet.showingHeart
                animated:pet.visible && stage.visible && !pet.reducedMotion
                petting:pet.showingHeart
            }
            MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                onEntered: pet.interacting=true
                onExited: { pet.interacting=false; pet.cursorSide=0 }
                onPositionChanged: function(mouse) { pet.cursorSide = mouse.x > parent.width/2 ? 1 : -1 }
                onClicked: pet.petMiso() }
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
