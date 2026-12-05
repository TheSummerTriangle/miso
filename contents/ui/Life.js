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
 {id:"visitor", title:"A tiny friend came to visit", face:"happy", weight:0, seconds:38}
];
function choose(random, hour, temperament, lastRare, now, previous, owned) {
    // One rare encounter at most every 24 hours. No offline simulation.
    if ((!lastRare || now - Number(lastRare) >= 86400000) && random() < 0.008)
        return events[8];
    var weights = [], total = 0;
    for (var i=0;i<8;i++) {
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
        weights.push(w); total+=w;
    }
    var r=random()*total;
    for (var j=0;j<8;j++) { r-=weights[j]; if(r<0) return events[j]; }
    return events[7];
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
    case "visitor": return [beat("Someone is here!",curious,"visitor",4,"hop"),beat("Spending time together",happy,"visitor",24,"sit",{id:"rabbit",chance:0.85}),beat("See you again",happy,"visitor",5,"hop"),beat("A quiet moment",idle,"",4)];
    default: return [beat("Watching the world",idle,"",16)];
    }
}
