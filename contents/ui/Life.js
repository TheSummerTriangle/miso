// SPDX-License-Identifier: GPL-3.0-or-later
// Miso's activity engine: a weighted, memory-aware chooser over a small set of
// multi-beat stories. The engine stays pure — the caller injects the random
// source, the clock and her persisted history — so every selection can be
// replayed deterministically in tests.
//
// Each activity carries:
//   kind     — her behavioural budget band: "feline" (ordinary cat things),
//              "rest" (quiet resting and watching), "hobby" (lifestyle pastimes)
//              and "rare" (unusual bursts). The base weights below roughly
//              follow 50% / 25% / 20% / 5% of picks; these are tunable targets,
//              not rigid quotas.
//   weight   — base pull before personality, context, history and time.
//   cooldown — minimum quiet gap (ms) before the same activity is eligible
//              again, so nothing — headphones very much included — turns into
//              a loop.
var events = [
 {id:"idle", title:"Watching the world", face:"idle", kind:"rest", weight:8, seconds:16},
 {id:"wander", title:"Going for a little walk", face:"right", kind:"feline", weight:22, seconds:14, cooldown:900000},
 {id:"groom", title:"Grooming a paw", face:"content", kind:"feline", weight:20, seconds:21, cooldown:2400000},
 {id:"stretch", title:"A long full-body stretch", face:"content", kind:"feline", weight:10, seconds:15, cooldown:2400000},
 {id:"yarn", title:"Playing with a ball of yarn", face:"playful", kind:"feline", weight:10, seconds:22, cooldown:3600000},
 {id:"imaginary", title:"Watching something only she can see", face:"curious", kind:"feline", weight:10, seconds:19},
 {id:"pounce", title:"Stalking something invisible", face:"playful", kind:"feline", weight:8, seconds:16, cooldown:3600000},
 {id:"nap", title:"Taking a little nap", face:"sleep", kind:"rest", weight:11, seconds:55, cooldown:3600000},
 {id:"doze", title:"Dozing in a warm spot", face:"sleepy", kind:"rest", weight:8, seconds:24, cooldown:2700000},
 {id:"read", title:"Reading a book", face:"curious", kind:"hobby", weight:2, seconds:27, cooldown:3600000},
 {id:"tea", title:"Enjoying a cup of tea", face:"happy", kind:"hobby", weight:2, seconds:22, cooldown:7200000},
 {id:"box", title:"Sitting in a cardboard box", face:"curious", kind:"hobby", weight:1, seconds:25, cooldown:7200000},
 {id:"fish", title:"Trying to catch a fish", face:"curious", kind:"hobby", weight:1, seconds:32, cooldown:7200000},
 {id:"butterfly", title:"Watching a butterfly", face:"curious", kind:"hobby", weight:2, seconds:26, cooldown:3600000},
 {id:"plant", title:"Watering her little plant", face:"curious", kind:"hobby", weight:1, seconds:21, cooldown:7200000},
 {id:"cuddle", title:"Cuddling her stuffed friend", face:"affectionate", kind:"hobby", weight:1, seconds:26, cooldown:7200000},
 {id:"paint", title:"Painting a tiny picture", face:"curious", kind:"hobby", weight:1, seconds:23, cooldown:10800000},
 {id:"zoomies", title:"A burst of sudden zoomies", face:"playful", kind:"rare", weight:10, seconds:20, cooldown:14400000},
 {id:"stargaze", title:"Stargazing with her telescope", face:"curious", kind:"rare", weight:18, seconds:29, cooldown:28800000},
 {id:"dance", title:"Doing a happy little dance", face:"happy", kind:"hobby", weight:1, seconds:13, cooldown:1800000},
 {id:"listen", title:"Relaxed with her headphones", face:"happy", kind:"hobby", weight:2, seconds:29, cooldown:3600000},
 {id:"visitor", title:"A tiny friend came to visit", face:"happy", kind:"rare", weight:0, seconds:38}
];
// Miso's own musical activities. Their small base weight keeps them part of
// her independent routine; media context invites them occasionally, and her
// persisted taste (bounded counts of her own activities, never user data)
// gently strengthens what she enjoys. Cooldowns keep them occasional even
// while music plays continuously.
var musicIds = ["dance","listen"];
var activityIds = events.map(function (e) { return e.id; });
var byId = {};
for (var ei=0;ei<events.length;ei++) byId[events[ei].id]=events[ei];

// Soft daily rhythm from the local clock (the same coarse categories awareness
// uses, but derived from the hour argument choose already receives, so the
// rhythm survives even when awareness is off). Bands are gentle nudges inside
// [0.7, 1.3]; randomness always keeps a surprise in reserve.
function timeBand(hour) {
    if (hour >= 22 || hour < 5) return "night";
    if (hour < 12) return "morning";
    if (hour < 17) return "afternoon";
    return "evening";
}
var BAND = {
    morning:    { stretch:1.3, groom:1.25, wander:1.15, yarn:1.1, doze:0.8, listen:0.8 },
    afternoon:  { yarn:1.2, pounce:1.2, box:1.15, fish:1.15, butterfly:1.2, plant:1.2, imaginary:1.15, zoomies:1.15 },
    evening:    { read:1.2, tea:1.2, cuddle:1.2, paint:1.15, listen:1.15, zoomies:0.8 },
    night:      { nap:1.25, doze:1.2, stargaze:1.3, wander:0.8, zoomies:0.7, yarn:0.8 }
};
function bandFactor(e, band) {
    // Stargazing belongs to the night; it is simply not eligible by day.
    if (e.id === "stargaze" && band !== "night") return 0;
    var table = BAND[band];
    var f = table && table[e.id] ? table[e.id] : 1;
    if (f < 0.7) f = 0.7;
    if (f > 1.3) f = 1.3;
    return f;
}

// Her behaviour history: a bounded list of "id:time" entries covering only
// her own activities inside the last 24 hours. Anything unknown or malformed
// is dropped, so this channel can never smuggle foreign data into a save.
function recentEvents(raw) {
    var out = [];
    var parts = raw ? String(raw).split(",") : [];
    for (var i=0;i<parts.length;i++) {
        var kv = parts[i].split(":");
        if (kv.length !== 2) continue;
        var k = kv[0].trim(), t = Number(kv[1]);
        if (activityIds.indexOf(k) >= 0 && isFinite(t)) out.push({id:k, t:t});
    }
    return out;
}
function recordRecent(raw, id, now) {
    var list = recentEvents(raw);
    list.push({id:id, t:now});
    list.sort(function(a,b){ return b.t-a.t; });   // newest first
    // Recent minutes matter most, so keep everything inside the last two
    // hours; beyond that each activity keeps only its three newest marks.
    // The whole list stays inside 24 hours and 48 entries either way, so
    // the saved string never grows.
    var fresh = 7200000, cutoff = now - 86400000, seen = {}, kept = [];
    for (var i=0;i<list.length && kept.length<48;i++) {
        var r = list[i];
        if (r.t < cutoff) continue;
        if (now - r.t >= fresh) {
            seen[r.id] = (seen[r.id]||0) + 1;
            if (seen[r.id] > 3) continue;
        }
        kept.push(r);
    }
    kept.reverse();
    return kept.map(function(r){ return r.id+":"+r.t; }).join(",");
}

// Repetition prevention: each of her recent picks gently lowers the pull of
// the same activity again, and an activity inside its own cooldown window is
// all but unreachable. This is what stops headphones (or anything else) from
// turning her day into a playlist.
function historyFactor(e, history, now) {
    if (!history || !history.length) return 1;
    var f = 1, day = 0, near = 0;
    for (var i=0;i<history.length;i++) {
        var r = history[i];
        if (r.id !== e.id) continue;
        var age = now - r.t;
        if (age < 0) continue;
        if (e.cooldown && age < e.cooldown) return 0.03;
        if (age < 86400000) day++;
        if (age < 10800000) near++;
    }
    if (near) f *= Math.pow(0.55, near);
    if (day) f *= Math.max(0.3, 1 - 0.16*day);
    return f < 0.15 ? 0.15 : f;
}

// Energy and mood, read off her own recent behaviour — no hidden state and no
// user data. Resting lately makes her lively; a burst of play tires her.
// The factors stay inside the same gentle band as everything else.
var LIVELY_KINDS = { feline: 1, rare: 1 };
var REST_IDS = { nap: 1, doze: 1, idle: 1 };
function energyFactor(e, history, now) {
    if (!history || !history.length) return 1;
    var rests = 0, play = 0, window = 10800000;
    for (var i=0;i<history.length;i++) {
        var r = history[i];
        if (now - r.t > window || now - r.t < 0) continue;
        if (REST_IDS[r.id]) rests++;
        else if (byId[r.id] && LIVELY_KINDS[byId[r.id].kind]) play++;
    }
    var energy = 0.5 + 0.18*rests - 0.12*play;
    if (energy < 0.25) energy = 0.25;
    if (energy > 1) energy = 1;
    var kind = byId[e.id] ? byId[e.id].kind : "rest";
    if (kind === "rare" || e.id === "yarn" || e.id === "pounce" || e.id === "dance")
        return Math.max(0.7, Math.min(1.3, 0.65 + 0.6*energy));
    if (REST_IDS[e.id])
        return Math.max(0.7, Math.min(1.3, 1.35 - 0.5*energy));
    return 1;
}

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
        if (e.id==="groom" || e.id==="stretch") f*=1.15;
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
// The per-activity cooldowns in `events` apply on top, so continuous playback
// still leaves long headphone-free stretches in her day.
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
    f *= 1 + count * 0.04;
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

function choose(random, hour, temperament, lastRare, now, previous, owned, ctx, tasteRaw, recentRaw) {
    // One rare encounter at most every 24 hours. No offline simulation.
    var last = events.length-1;
    if ((!lastRare || now - Number(lastRare) >= 86400000) && random() < 0.008)
        return events[last];
    var taste = typeof tasteRaw === "string" ? tasteCounts(tasteRaw) : (tasteRaw||{});
    var history = recentEvents(recentRaw);
    var band = timeBand(hour);
    var weights = [], total = 0;
    for (var i=0;i<last;i++) {
        var e=events[i], w=e.weight;
        if (e.id===previous) w*=0.25;
        if ((hour>=23 || hour<6) && e.id==="nap") w*=3;
        if (temperament==="Curious" && ["read","box","butterfly","plant","paint","imaginary"].indexOf(e.id)>=0) w*=1.7;
        if (temperament==="Cozy" && ["nap","tea","cuddle","doze"].indexOf(e.id)>=0) w*=1.7;
        if (temperament==="Adventurous" && ["fish","wander","pounce","zoomies"].indexOf(e.id)>=0) w*=1.7;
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
        w*=bandFactor(e,band);
        w*=historyFactor(e,history,now);
        w*=energyFactor(e,history,now);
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
// injected so outcomes can be tested without a graphical runtime. Every
// prop-carrying story ends with an empty prop, so a finished activity always
// puts its props away; an interrupted one is cleaned up by the runtime.
function story(id, random) {
    var curious="curious", happy="happy", idle="idle", content="content", playful="playful";
    var sleepy="sleepy", affectionate="affectionate";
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
    case "nap":
        // Comfortable naps land in varied positions: curled up, in a loaf, or
        // flopped on her side. The first roll favours the classic curl.
        var pos = random()<0.55 ? "curl" : random()<0.5 ? "loaf" : "side";
        return [beat("Getting comfortable",idle,"",4,"stretch"),
            beat(pos==="curl"?"Dreaming in a curl":pos==="loaf"?"A contented loaf nap":"Flopped over and dozing", "sleep","",42,pos,{id:"pillow",chance:0.4}),
            beat("A big stretch",happy,"",4,"stretch")];
    case "wander": return [beat("Going for a little walk",idle,"",6,"walk"),beat("Looking around",curious,"",5),beat("Walking back",idle,"",6,"walk")];
    case "dance": return [beat("A happy little dance",happy,"",5,"dance"),beat("Twirl and sway",happy,"",4,"dance"),beat("Catching her breath",idle,"",4,"rest")];
    case "listen": return [beat("Putting on her little headphones",curious,"headphones",4,"sit"),beat("Swaying softly",happy,"headphones",12,"rest"),beat("One more song",happy,"headphones",9,"rest"),beat("Taking a breather",idle,"",4,"rest")];
    case "visitor": return [beat("Someone is here!",curious,"visitor",4,"hop"),beat("Spending time together",happy,"visitor",24,"sit",{id:"rabbit",chance:0.85}),beat("See you again",happy,"visitor",5,"hop"),beat("A quiet moment",idle,"",4)];
    case "groom": return [beat("Settling down to wash",curious,"",3,"sit"),beat("A paw, neat and tidy",content,"",5,"groom"),beat("Behind the ear",content,"",5,"groom"),beat("One last lick",content,"",4,"groom"),beat("All tidy again",happy,"",3,"rest")];
    case "stretch": return [beat("Waking up her legs",idle,"",3,"sit"),beat("A long stretch, front and back",content,"",6,"stretch"),beat("Shaking it out",happy,"",3,"hop"),beat("Settling back down",idle,"",3,"rest")];
    case "yarn": return [beat("A ball of yarn rolls by",curious,"yarn",3),beat("One careful bat",playful,"yarn",4,"hop"),beat("Chasing it across the floor",curious,"yarn",6,"walk"),beat("Pouncing on it",playful,"yarn",3,"hop"),beat("Leaving it for later",happy,"",3,"rest")];
    case "imaginary": return [beat("Something is over there",curious,"",4),beat("Watching it very closely",curious,"",7),beat("It scampers away",playful,"",3,"hop"),beat("Hmm. Nothing there at all",idle,"",4,"rest")];
    case "pounce": return [beat("A slow, low crouch",curious,"",4,"crouch"),beat("Wiggling, lining up the jump",curious,"",3,"crouch"),beat("Pounce!",happy,"",3,"hop"),beat("Got nothing. Worth it",playful,"",4,"rest")];
    case "doze": return [beat("A warm spot by the window",sleepy,"",4,"sit"),beat("Dozing, ears still listening",sleepy,"",16,"loaf"),beat("Back awake",content,"",4,"stretch")];
    case "zoomies": return [beat("A sudden burst of energy",playful,"",2,"hop"),beat("Zoom!",playful,"",6,"walk"),beat("Another lap, for luck",playful,"",6,"walk"),beat("Skidding to a stop",happy,"",3,"crouch"),beat("Casual, as if nothing happened",idle,"",4,"groom")];
    case "plant": return [beat("Fetching the little watering can",curious,"can",4,"walk"),beat("A drink for the plant",curious,"plant",9,"sit"),beat("Wiping a leaf clean",content,"plant",5,"peek"),beat("Back to her round",idle,"",3,"walk")];
    case "cuddle": return [beat("Finding her stuffed friend",curious,"toy",3),beat("A few affectionate nudges",affectionate,"toy",8,"sit"),beat("A short contented nap",sleepy,"toy",10,"curl"),beat("Tucking it away for later",content,"",3,"rest")];
    case "stargaze": return [beat("Carrying out the tiny telescope",curious,"telescope",5,"walk"),beat("The sky is full of little dots",curious,"telescope",11,"sit"),beat("One more look",content,"telescope",8,"sit"),beat("Bedtime calls her",sleepy,"",4,"walk")];
    case "paint": return [beat("Setting up the tiny easel",curious,"easel",4),beat("A few careful strokes",curious,"easel",10,"peek"),beat("Stepping back to look",content,"easel",5,"sit"),beat("Done. A masterpiece",happy,"",3,"rest")];
    default: return [beat("Watching the world",idle,"",16)];
    }
}
