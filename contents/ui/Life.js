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
function choose(random, hour, temperament, lastRare, now, previous) {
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
