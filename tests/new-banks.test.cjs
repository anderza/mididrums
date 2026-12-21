const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),path=require('node:path');
const t=fs.readFileSync(path.join(__dirname,'..','web','template.html'),'utf8');
const data=JSON.parse(fs.readFileSync(path.join(__dirname,'..','web','kitdata.json'),'utf8'));
const ctx={KITDATA:data,store:{get:()=>null},kit:{v:'ander-rock'},decoded:{},console}; vm.createContext(ctx);
let part=t.slice(t.indexOf('function kitHashes('),t.indexOf('function impulse('))+t.slice(t.indexOf('const SOUNDS ='),t.indexOf('async function loadKit()'));
vm.runInContext(part,ctx);
const run=s=>vm.runInContext(s,ctx);
for(const v of ['ander-rock','ander-modern']){
 run('kit.v='+JSON.stringify(v));
 const lo=run('soundFor(36,64)[0][0]'),hi=run('soundFor(36,120)[0][0]');
 assert.notEqual(lo,hi);assert(run('kitHashes()').has(lo));assert(run('kitHashes()').has(hi));
 assert.equal(hi,data.k[v]['36'][0]);assert.equal(lo,data.l[v]['36'][0]);
}
run('kit.v="0"');assert.equal(run('soundFor(36,64)[0][0]'),run('soundFor(36,120)[0][0]'));
run('kit.v="ander-rock";sndSel.kick="std"');assert.equal(run('soundFor(36,64)[0][0]'),data.k['0']['36'][0]);assert.equal(run('soundFor(36,120)[0][0]'),data.k['0']['36'][0]);
console.log('New banks: velocity selection, preload, fallback/override passed.');
