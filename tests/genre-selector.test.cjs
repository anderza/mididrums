const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),path=require('path');
const t=fs.readFileSync(path.join(__dirname,'../web/template.html'),'utf8'), data=JSON.parse(fs.readFileSync(path.join(__dirname,'../web/kitdata.json'),'utf8'));
const section=(a,b)=>t.slice(t.indexOf(a),t.indexOf(b,t.indexOf(a)));
const elements={},storage={},timers=new Map();let timer=0,now=0,auditions=0;
const $=id=>elements[id]??=( {innerHTML:'',textContent:'',listeners:{},addEventListener(n,cb){this.listeners[n]=cb}} );
const ctx={KITDATA:data,$,store:{get:k=>storage[k],set:(k,v)=>storage[k]=v},navigator:{},ctx:{state:'running',currentTime:1},initAudio(){},showRoom(){},fitToKit(){},applyFx(){},setStatus(s){ctx.status=s},sheet(id,open){ctx.sheet={id,open}},playing:false,hit(){auditions++},setTimeout(f){timers.set(++timer,f);return timer},clearTimeout(id){timers.delete(id)},Date:{now:()=>now},decoded:{},pendingDrums:new Map(),decodeSample:async()=>({duration:1}),console};
vm.createContext(ctx);
vm.runInContext(section('const KITS =','const GROUPS =')+section('let genreChoices=','function b64ToBuf')+section('function kitHashes(','function impulse(')+section('const SOUNDS =','async function loadKit()')+section('function renderKits(){',"$('pads').innerHTML"),ctx);
const run=s=>vm.runInContext(s,ctx);
const event=(id,type,extra={})=>({target:{closest:()=>({dataset:{id,...extra}})},button:0,clientX:10,clientY:10,pointerId:1,preventDefault(){},type,...extra});
(async()=>{
 const counts=run('Object.values(KIT_VARIANTS).map(x=>x.length)');assert.equal(counts.join(','),'5,5,5,5,5,5');
 for(const genre of Object.keys(run('KIT_VARIANTS'))){
  const opts=run('KIT_VARIANTS['+JSON.stringify(genre)+']');
  for(const v of opts){
   const kit=run('resolveKit('+JSON.stringify(genre)+','+JSON.stringify(v.key)+')');
   assert(data.k[kit.v]);assert(kit.fx&&kit.mixKey);if(genre!=='electro')assert(!['0','11','16','21'].includes(kit.v));
   for(const n of [36,38,42,45,49,51])assert(data.k[kit.v][n]&&data.s[data.k[kit.v][n][0]]);
   assert(await run('useKit('+JSON.stringify(genre)+','+JSON.stringify(v.key)+',true)'));
   assert.equal(run('kit.variant'),v.key);
   assert(run('[...kitHashes()].every(h=>!!decoded[h])'));
  }
 }
 assert.equal(run("resolveKit('rock').v"),'ander-rock');assert.equal(run("resolveKit('modern').v"),'ander-modern');
 await run("useKit('modern','original',true)");
 const k=$('kits');
 k.listeners.pointerdown(event('punk','pointerdown'));const hold=[...timers.values()].pop();hold();k.listeners.pointerup(event('punk','pointerup'));
 assert.equal(ctx.sheet.id,'kitSheet'); assert.equal(run('kitPickerId'),'punk');
 await k.listeners.click(event('punk','click'));assert.equal(run('kit.id'),'modern');assert.equal(auditions,0);
 await $('kitOptions').listeners.click(event('punk','click',{variant:'ludwig'}));
 assert.equal(run('kit.variant'),'ludwig');assert.equal(JSON.parse(storage.kitVariants1).punk,'ludwig');assert(auditions>0);
 now+=1500;k.listeners.pointerdown(event('rock','pointerdown'));k.listeners.pointerup(event('rock','pointerup'));await k.listeners.click(event('rock','click'));
 assert.equal(run('kit.id'),'rock');assert.equal(run('kit.variant'),'hard'); // retained prior selection
 console.log('30 genre options, per-genre persistence, preload, long-press release suppression, tap, whole-kit selection: passed');
})().catch(e=>{console.error(e);process.exit(1)});
