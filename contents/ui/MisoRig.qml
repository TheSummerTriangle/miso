// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import "Motion.js" as Motion

// Miso's layered rig. All motion math lives in Motion.js as pure functions
// of `phase` and pose inputs; this file only wires values to layers.
// Pose targets change rarely and are smoothed with Behaviors (compatible
// poses blend between each other); rhythmic motion is analytic and exactly
// zero when `animated` is false, so reduced motion is completely static.
Item {
    id: rig
    property string face: "idle"
    // Clean expression name (no blink/gaze suffixes) driving ear posture.
    property string expression: "idle"
    property string pose: "rest"
    property bool moving: false
    property bool animated: true
    property bool petting: false
    property int direction: 1
    property real phase: 0
    property real breath: 0
    property real wag: 0
    // Restraint gaze: -1..1, smoothed, and only ever set briefly by the caller.
    property real gaze: 0
    // Transient head tilt for microbehaviors (a curious tilt, a nuzzle lean).
    property real tiltExtra: 0
    // Sleep twitch envelope (-1..1) and which ear it lands on (0 = both).
    property real earTwitch: 0
    property int twitchSide: 1
    property int pendingFlicks: 0
    readonly property bool sleeping: pose === "curl"
    readonly property bool seated: pose === "sit"
    readonly property bool stretching: pose === "stretch"
    readonly property bool dancing: pose === "dance"
    readonly property bool hopping: pose === "hop"
    readonly property bool grooming: pose === "groom"
    readonly property bool crouching: pose === "crouch"

    Behavior on gaze { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutSine } }
    Behavior on tiltExtra { enabled: rig.animated; NumberAnimation { duration: 360; easing.type: Easing.InOutSine } }

    // One cycle clock for all rhythmic motion, tempo per movement kind.
    NumberAnimation on phase {
        from: 0; to: 1; loops: Animation.Infinite
        duration: rig.dancing ? 760 : rig.hopping ? 1150 : rig.crouching ? 900 : 820
        running: rig.animated && (rig.moving || rig.hopping || rig.dancing || rig.grooming || rig.crouching)
        onStopped: rig.phase = 0
    }
    // Breathing: shallow and unhurried awake, slower and deeper asleep.
    SequentialAnimation on breath {
        running: rig.animated; loops: Animation.Infinite
        NumberAnimation { to: rig.sleeping ? 1.6 : 1; duration: rig.sleeping ? 2300 : 1900; easing.type: Easing.InOutSine }
        NumberAnimation { to: 0; duration: rig.sleeping ? 2900 : 2300; easing.type: Easing.InOutSine }
        onStopped: rig.breath = 0
    }
    // The tail's own slow idle sway; quicker when she is being petted.
    SequentialAnimation on wag {
        running: rig.animated && !rig.sleeping; loops: Animation.Infinite
        NumberAnimation { to: 9; duration: rig.petting ? 420 : 900; easing.type: Easing.InOutSine }
        NumberAnimation { to: -6; duration: rig.petting ? 520 : 1300; easing.type: Easing.InOutSine }
        NumberAnimation { to: 0; duration: rig.petting ? 260 : 700; easing.type: Easing.InOutSine }
        onStopped: rig.wag = 0
    }

    // Smoothed pose targets: every layer eases to the new pose together.
    property real headDrop: Motion.headDrop(pose, petting)
    property real bodyDrop: Motion.bodyDrop(pose)
    property real lean: Motion.lean(pose, petting, moving, direction)
    property real tailRest: Motion.tailRest(pose, petting)
    property real torsoSpread: Motion.torsoSpread(pose)
    property real torsoSquash: Motion.torsoSquash(pose)
    property real tuck: Motion.pawTuck(pose)
    property real tuckY: Motion.pawTuckY(pose)
    property real scarfRest: Motion.scarfTipRest(pose)
    Behavior on headDrop { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutSine } }
    Behavior on bodyDrop { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutSine } }
    Behavior on lean { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutSine } }
    Behavior on tailRest { enabled: rig.animated; NumberAnimation { duration: 280; easing.type: Easing.InOutSine } }
    Behavior on torsoSpread { enabled: rig.animated; NumberAnimation { duration: 350; easing.type: Easing.InOutSine } }
    Behavior on torsoSquash { enabled: rig.animated; NumberAnimation { duration: 350; easing.type: Easing.InOutSine } }
    Behavior on tuck { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutCubic } }
    Behavior on tuckY { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutCubic } }
    Behavior on scarfRest { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutSine } }

    // Grooming: one forepaw rises toward the face as a smoothed pose target
    // (it blends in, holds, and blends back out; static under reduced motion).
    property real pawLift: Motion.pawRaise(pose, 1)
    property real pawLean: Motion.pawReach(pose, 1)
    Behavior on pawLift { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutCubic } }
    Behavior on pawLean { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutCubic } }

    // Rhythmic values (analytic; zero unless moving/dancing/hopping + animated).
    readonly property bool walkActive: animated && moving
    readonly property bool danceActive: animated && dancing
    readonly property bool hopActive: animated && hopping
    readonly property bool groomActive: animated && grooming
    readonly property bool crouchActive: animated && crouching
    readonly property real gaitLift: Motion.bodyLift(phase, walkActive)
    readonly property real headSteady: Motion.headLift(phase, walkActive)
    readonly property real gaitX: Motion.danceSway(phase, danceActive) * 2.2
    readonly property real bob: Motion.danceBounce(phase, danceActive)
    readonly property real hopJ: Motion.hopJump(phase, hopActive)
    readonly property real hopC: Motion.hopCrouch(phase, hopActive)
    readonly property real lick: Motion.lickDip(phase, groomActive)
    readonly property real wiggle: Motion.crouchWiggle(phase, crouchActive)
    readonly property real airTime: hopJ + bob   // anything airborne shares this
    readonly property real earGait: Motion.earGait(phase, walkActive) * direction
    readonly property real earSway: Motion.danceSway(phase, danceActive)

    // Occasional dream twitch while asleep: an ear flick (sometimes a quick
    // double), with the tail joining softly. Visual only — never simulation.
    Timer {
        id: twitchTimer
        interval: 9000; repeat: false
        running: rig.animated && rig.sleeping
        onTriggered: {
            var plan = Motion.sleepTwitchPlan(Math.random)
            rig.pendingFlicks = plan.doubles
            rig.twitchSide = plan.side
            if (!flickSeq.running) flickSeq.restart()
            twitchTimer.interval = Motion.sleepTwitchGap(Math.random)
            twitchTimer.restart()
        }
    }
    SequentialAnimation {
        id: flickSeq
        NumberAnimation { target: rig; property: "earTwitch"; to: 1; duration: 80; easing.type: Easing.OutQuad }
        NumberAnimation { target: rig; property: "earTwitch"; to: -0.6; duration: 140; easing.type: Easing.InOutSine }
        NumberAnimation { target: rig; property: "earTwitch"; to: 0; duration: 260; easing.type: Easing.InOutSine }
        onFinished: {
            if (rig.pendingFlicks > 1) { rig.pendingFlicks = 1; flickGap.restart() }
            else rig.pendingFlicks = 0
        }
    }
    Timer { id: flickGap; interval: 240; onTriggered: { if (rig.animated && rig.sleeping && !flickSeq.running) flickSeq.restart() } }

    // Awake ear flick for microbehaviors: the same organic flick envelope as
    // the sleep twitches, landed on one ear (side ±1) or softly on both (0).
    function flickEar(side) {
        if (!rig.animated || flickSeq.running) return
        rig.pendingFlicks = 1
        rig.twitchSide = side
        flickSeq.restart()
    }

    Item {
        width: 160; height: 144; anchors.centerIn: parent
        scale: Math.min(rig.width / 160, rig.height / 144)
        Image {
            anchors.fill: parent; source: "../images/rig/shadow.svg"
            // The shadow softens and shrinks as she leaves the ground.
            opacity: 1 - Math.min(0.4, Math.abs(rig.airTime) * 0.05)
            transform: Scale { origin.x: 77; origin.y: 128; xScale: Math.max(0.85, 1 + rig.airTime * 0.012); yScale: Math.max(0.9, 1 + rig.airTime * 0.006) }
        }
        Image {
            anchors.fill: parent; source: "../images/rig/tail.svg"
            // Base rides with the body; angle = rest + idle wag + counter-sway
            // against the gait + lagged dance sway + a soft sleep flick.
            transform: [
                Translate { x: rig.gaitX * 0.7; y: rig.bodyDrop * 0.5 + rig.gaitLift + rig.airTime + rig.breath * 0.4 },
                Rotation { origin.x: 105; origin.y: 109
                    angle: rig.tailRest + rig.wag
                        + Motion.tailSway(rig.phase, rig.walkActive, rig.direction)
                        + Motion.danceTail(rig.phase, rig.danceActive)
                        + rig.earTwitch * 3 }
            ]
        }
        Image {
            anchors.fill: parent; source: "../images/rig/torso.svg"
            // Squash from the crouch rides on top of the smoothed pose scale.
            transform: [
                Scale { origin.x: 75; origin.y: 123.5
                    xScale: rig.torsoSpread
                    yScale: rig.torsoSquash * Motion.breathTorsoScale(rig.breath) * (1 - rig.hopC * 0.008) },
                Translate { x: rig.gaitX + rig.wiggle; y: rig.bodyDrop + rig.gaitLift + rig.hopJ + rig.hopC + rig.bob + Motion.breathTorsoY(rig.breath) }
            ]
        }
        Image {
            anchors.fill: parent; source: "../images/rig/paw-left.svg"
            // Paws stay planted while walking (the body lifts over them),
            // lift together on hops and dance bounces, tuck in when curled,
            // and the left forepaw rises to the face while grooming.
            transform: Translate {
                x: Motion.pawSwingX(rig.phase, rig.walkActive, 1, rig.direction)
                    + rig.tuck + rig.direction * 3 * rig.earSway
                    + rig.direction * 4 * Motion.danceTap(rig.phase, rig.danceActive, 1)
                    + rig.pawLean
                y: Motion.pawSwingY(rig.phase, rig.walkActive, 1)
                    + rig.tuckY + rig.airTime - 3 * Motion.danceTap(rig.phase, rig.danceActive, 1)
                    - rig.pawLift
            }
        }
        Image {
            anchors.fill: parent; source: "../images/rig/paw-right.svg"
            transform: Translate {
                x: Motion.pawSwingX(rig.phase, rig.walkActive, -1, rig.direction)
                    - rig.tuck - rig.direction * 3 * rig.earSway
                    + rig.direction * 4 * Motion.danceTap(rig.phase, rig.danceActive, -1)
                y: Motion.pawSwingY(rig.phase, rig.walkActive, -1)
                    + rig.tuckY + rig.airTime - 3 * Motion.danceTap(rig.phase, rig.danceActive, -1)
            }
        }
        Item {
            id: headAssembly
            anchors.fill: parent
            // Head lags the body's sway a little and steadies through the
            // walk, so turns and stops have visible follow-through.
            transform: [
                Rotation { origin.x: 72; origin.y: 92
                    angle: headAssembly.tilt
                        + Motion.wave(rig.phase, 0.1) * 1.6 * rig.direction * (rig.walkActive ? 1 : 0)
                        + Motion.danceHeadTilt(rig.phase, rig.danceActive) },
                Translate { x: rig.gaitX * 0.4; y: headAssembly.drop + rig.headSteady + rig.airTime + rig.lick + Motion.breathHeadY(rig.breath) }
            ]
            property real drop: rig.headDrop + rig.hopC * 0.6
            property real tilt: rig.lean + rig.tiltExtra + Motion.gazeTilt(rig.gaze)
            Behavior on drop { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutSine } }
            Behavior on tilt { enabled: rig.animated; NumberAnimation { duration: 420; easing.type: Easing.InOutSine } }
            // Ears ride with the head and carry their own small lag, breath,
            // expression posture and flicks (dream or microbehavior). Drawn
            // under the head like the master poses.
            Image {
                anchors.fill: parent; source: "../images/rig/ear-left.svg"
                transform: Rotation { origin.x: 46; origin.y: 48
                    angle: Motion.earAngle(rig.earGait, rig.earSway, Motion.breathEar(rig.breath), rig.earTwitch, rig.twitchSide, -1, rig.petting)
                        + Motion.expressionEar(rig.expression, -1) }
            }
            Image {
                anchors.fill: parent; source: "../images/rig/ear-right.svg"
                transform: Rotation { origin.x: 98; origin.y: 48
                    angle: Motion.earAngle(rig.earGait, rig.earSway, Motion.breathEar(rig.breath), rig.earTwitch, rig.twitchSide, 1, rig.petting)
                        + Motion.expressionEar(rig.expression, 1) }
            }
            // Keep all expressions loaded so a blink never flashes a blank frame.
            Repeater {
                model: ["idle", "blink", "curious", "happy", "sleep", "left", "right",
                        "content", "playful", "sleepy", "affectionate", "surprised", "annoyed",
                        "idle-half", "curious-half", "content-half", "playful-half",
                        "sleepy-half", "surprised-half", "annoyed-half",
                        "idle-glL", "idle-glR", "curious-glL", "curious-glR",
                        "content-glL", "content-glR", "playful-glL", "playful-glR",
                        "surprised-glL", "surprised-glR", "annoyed-glL", "annoyed-glR"]
                Image { required property string modelData; anchors.fill: parent; source: "../images/rig/head-" + modelData + ".svg"; visible: rig.face === modelData }
            }
            Image {
                anchors.fill: parent; source: "../images/rig/scarf-tip.svg"
                // The loose end lags the body by ~12% of the gait cycle.
                transform: Rotation { origin.x: 95; origin.y: 101.5
                    angle: rig.scarfRest + rig.wag * 0.4 + rig.breath * 0.6
                        + Motion.scarfTipWalk(rig.phase, rig.walkActive, rig.direction)
                        + (rig.danceActive ? rig.earSway * rig.direction * 5 : 0) }
            }
            Image { anchors.fill: parent; source: "../images/rig/scarf.svg" }
        }
    }
}
