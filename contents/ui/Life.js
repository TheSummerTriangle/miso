// SPDX-License-Identifier: GPL-3.0-or-later
var events = [
 {id:"idle", title:"Watching the world", face:"idle", weight:24, seconds:16},
 {id:"wander", title:"Going for a little walk", face:"right", weight:18, seconds:14},
 {id:"read", title:"Reading a book", face:"curious", weight:12, seconds:27},
 {id:"tea", title:"Enjoying a cup of tea", face:"happy", weight:10, seconds:22},
 {id:"fish", title:"Trying to catch a fish", face:"curious", weight:9, seconds:32},
 {id:"box", title:"Investigating a cardboard box", face:"curious", weight:9, seconds:25},
 {id:"nap", title:"Taking a little nap", face:"sleep", weight:12, seconds:55},
 {id:"butterfly", title:"Watching a butterfly", face:"curious", weight:6, seconds:26},
 {id:"dance", title:"Doing a happy little dance", face:"happy", weight:5, seconds:13},
 {id:"listen", title:"Relaxed with her headphones", face:"happy", weight:6, seconds:29},
 {id:"visitor", title:"A tiny friend came to visit", face:"happy", weight:0, seconds:38}
];
// Miso's own musical activities. Their small base weight keeps them part of
// her independent routine; media context invites them occasionally, and her
// persisted taste (bounded counts of her own activities, never user data)
// gently strengthens what she enjoys.
var musicIds = ["dance","listen"];
// Optional awareness context nudges probabilities gently. Every factor stays
// within [0.8, 1.3] so Miso keeps her own routines: context shifts her mood,
// it never scripts her, and unknown or missing information changes nothing.
function contextFactor(e, ctx) {
    var f = 1;
    if (!ctx) return f;
    var tod = ctx.timeOfDay;
    if (tod === "night") {
        if (e.id==="nap") f*=1.25;
        if (e.id==="read") f*=1.1;
        if (e.id==="wander" || e.id==="butterfly") f*=0.85;
    } else if (tod === "morning") {
        if (e.id==="wander" || e.id==="fish") f*=1.15;
    } else if (tod === "evening") {
        if (e.id==="tea") f*=1.15;
        if (e.id==="read") f*=1.1;
    }
    var s = ctx.season;
    if (s === "winter") {
        if (e.id==="nap") f*=1.15;
        if (e.id==="tea") f*=1.2;
    } else if (s === "summer") {
        if (e.id==="butterfly") f*=1.2;
        if (e.id==="fish") f*=1.15;
        if (e.id==="wander") f*=1.05;
    } else if (s === "spring") {
        if (e.id==="butterfly") f*=1.15;
        if (e.id==="wander") f*=1.1;
    } else if (s === "autumn") {
        if (e.id==="read") f*=1.2;
    }
    if (ctx.holiday) {
        if (e.id==="tea" || e.id==="box") f*=1.15;
    }
    if (ctx.mediaStatus === "playing" && e.id==="idle") f*=1.2;
    var mood = ctx.mediaMood;
    if (mood === "calm") {
        if (e.id==="tea" || e.id==="read" || e.id==="nap") f*=1.1;
    } else if (mood === "lively") {
        if (e.id==="wander" || e.id==="fish") f*=1.15;
    }
    if (f < 0.8) f = 0.8;
    if (f > 1.3) f = 1.3;
    return f;
}

// Musical activities are invited only when media awareness is enabled and
// playback is identifiable ("playing"); otherwise they stay a rare whim of
// her own. Personality sets her preference for the broad categories (calm
// vs lively): Cozy leans to quiet listening, Adventurous to dancing, and
// Curious enjoys either. Her persisted taste adds a small bounded bonus of
// her own activity counts — never any user listening data. Every factor is
// clamped, and track changes only shift the next pick, never trigger her.
function musicFactor(e, temperament, ctx, taste) {
    if (musicIds.indexOf(e.id) < 0) return 1;
    var playing = !!ctx && ctx.mediaStatus === "playing";
    var mood = playing ? ctx.mediaMood : undefined;
    var f = playing ? 1.25 : 0.8;
    if (mood === "calm") {
        if (e.id === "listen") f *= temperament==="Cozy" ? 1.3 : temperament==="Adventurous" ? 0.8 : 1.05;
        if (e.id === "dance" && temperament !== "Adventurous") f *= 0.85;
    } else if (mood === "lively") {
        if (e.id === "dance") f *= temperament==="Adventurous" ? 1.3 : temperament==="Cozy" ? 0.8 : 1.05;
        if (e.id === "listen" && temperament !== "Cozy") f *= 0.85;
    } else if (temperament === "Curious") {
        f *= 1.1;
    }
    var count = taste && taste[e.id] ? taste[e.id] : 0;
    f *= 1 + count * 0.05;
    if (f < 0.8) f = 0.8;
    if (f > 2) f = 2;
    return f;
}

// Her own persisted taste: "dance:2,listen:1". Only her activity ids and
// bounded counts survive; anything else (including accidental keys) is
// dropped, so no user listening history, titles, artists or URLs can be
// stored through this channel.
function tasteCounts(raw) {
    var out = {};
    var parts = raw ? String(raw).split(",") : [];
    for (var i=0;i<parts.length;i++) {
        var kv = parts[i].split(":");
        if (kv.length !== 2) continue;
        var k = kv[0].trim(), n = parseInt(kv[1],10);
        if (musicIds.indexOf(k) >= 0 && isFinite(n) && n > 0) out[k] = Math.min(5,n);
    }
    return out;
}
function recordTaste(raw, id) {
    if (musicIds.indexOf(id) < 0) return raw ? String(raw) : "";
    var c = tasteCounts(raw);
    c[id] = Math.min(5, (c[id]||0) + 1);
    var out = [];
    for (var i=0;i<musicIds.length;i++) if (c[musicIds[i]]) out.push(musicIds[i]+":"+c[musicIds[i]]);
    return out.join(",");
}

function choose(random, hour, temperament, lastRare, now, previous, owned, ctx, tasteRaw) {
    // One rare encounter at most every 24 hours. No offline simulation.
    var last = events.length-1;
    if ((!lastRare || now - Number(lastRare) >= 86400000) && random() < 0.008)
        return events[last];
    var taste = typeof tasteRaw === "string" ? tasteCounts(tasteRaw) : (tasteRaw||{});
    var weights = [], total = 0;
    for (var i=0;i<last;i++) {
        var e=events[i], w=e.weight;
        if (e.id===previous) w*=0.25;
        if ((hour>=23 || hour<6) && e.id==="nap") w*=3;
        if (temperament==="Curious" && ["read","box","butterfly"].indexOf(e.id)>=0) w*=1.7;
        if (temperament==="Cozy" && ["nap","tea"].indexOf(e.id)>=0) w*=1.7;
        if (temperament==="Adventurous" && ["fish","wander"].indexOf(e.id)>=0) w*=1.7;
        // Possessions gently shape the day. They never add upkeep or penalties.
        if (owned && Array.isArray(owned)) {
            if (owned.indexOf("book")>=0 && e.id==="read") w*=1.35;
            if (owned.indexOf("teacup")>=0 && e.id==="tea") w*=1.35;
            if (owned.indexOf("pillow")>=0 && e.id==="nap") w*=1.3;
            if (owned.indexOf("plant")>=0 && e.id==="butterfly") w*=1.35;
            if (owned.indexOf("moonstone")>=0 && e.id==="wander") w*=1.25;
            if (owned.indexOf("rabbit")>=0 && e.id==="idle") w*=1.1;
        }
        w*=musicFactor(e,temperament,ctx,taste);
        w*=contextFactor(e,ctx);
        weights.push(w); total+=w;
    }
    var r=random()*total;
    for (var j=0;j<last;j++) { r-=weights[j]; if(r<0) return events[j]; }
    return events[0];
}
function appendJournal(raw, title, now) {
    var j=[]; try { j=JSON.parse(raw); if(!Array.isArray(j)) j=[]; } catch(e) {}
    j.unshift({title:title, time:now}); return JSON.stringify(j.slice(0,20));
}
function discover(raw,id) {
    var a=raw?raw.split(","):[]; if(a.indexOf(id)<0) a.push(id); return a.join(",");
}

// A reward may only be claimed when its beat is actually reached. Interrupted
// stories never advance to the reward beat, so nothing is awarded early.
function rewardFor(beat, random) {
    if (!beat || !beat.reward) return null;
    if (typeof random !== "function") return null;
    return random() < beat.reward.chance ? beat.reward.id : null;
}

// Each story is a short sequence of independently timed poses. Randomness is
// injected so outcomes can be tested without a graphical runtime.
function story(id, random) {
    var curious="curious", happy="happy", idle="idle";
    function beat(title, face, prop, seconds, action, reward) {
        var b = {title:title, face:face, prop:prop, seconds:seconds, action:action||"rest"};
        if (reward) b.reward = reward;
        return b;
    }
    switch(id) {
    case "fish":
        var caught=random()<0.55;
        return [beat("Looking for a fishing spot",curious,"",3,"walk"),
            beat("Waiting for a bite",curious,"fish",13,"sit"),
            beat("Something is nibbling!",curious,"fish",3,"hop"),
            beat(caught?"Caught a little fish!":"It got away!",caught?happy:curious,caught?"fish":"",5,caught?"hop":"rest",caught?{id:"moonstone",chance:0.7}:null),
            beat("Time to head home",idle,"",4,"walk")];
    case "box": return [beat("What is inside?",curious,"box",5),beat("Investigating…",curious,"box",5,"peek"),beat("A fine place to sit",happy,"box",12,"sit"),beat("Leaving the box for later",idle,"",3,"walk")];
    case "read": return [beat("Found a little book",curious,"read",4),beat("Absorbed in a story",idle,"read",15,"sit",{id:"book",chance:0.5}),beat("One more page",happy,"read",5,"peek"),beat("Closing the book",idle,"",3)];
    case "tea": return [beat("Making tea",curious,"tea",5),beat("A little too hot",curious,"tea",5,"peek"),beat("Perfect temperature",happy,"tea",10,"sit",{id:"teacup",chance:0.5}),beat("All done!",happy,"",3)];
    case "butterfly": return [beat("Something fluttered past",curious,"butterfly",5),beat("Following a butterfly",curious,"butterfly",9,"walk",{id:"plant",chance:0.5}),beat("Almost caught it!",happy,"butterfly",3,"hop"),beat("Off it goes",idle,"",5)];
    case "nap": return [beat("Getting comfortable",idle,"",4,"stretch"),beat("Dreaming", "sleep","",42,"curl",{id:"pillow",chance:0.4}),beat("A big stretch",happy,"",4,"stretch")];
    case "wander": return [beat("Going for a little walk",idle,"",6,"walk"),beat("Looking around",curious,"",5),beat("Walking back",idle,"",6,"walk")];
    case "dance": return [beat("A happy little dance",happy,"",5,"dance"),beat("Twirl and sway",happy,"",4,"dance"),beat("Catching her breath",idle,"",4,"rest")];
    case "listen": return [beat("Putting on her little headphones",curious,"headphones",4,"sit"),beat("Swaying softly",happy,"headphones",12,"rest"),beat("One more song",happy,"headphones",9,"rest"),beat("Taking a breather",idle,"",4,"rest")];
    case "visitor": return [beat("Someone is here!",curious,"visitor",4,"hop"),beat("Spending time together",happy,"visitor",24,"sit",{id:"rabbit",chance:0.85}),beat("See you again",happy,"visitor",5,"hop"),beat("A quiet moment",idle,"",4)];
    default: return [beat("Watching the world",idle,"",16)];
    }
}
