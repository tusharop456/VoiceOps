// Offline DOM/network fixtures. No provider requests.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const nodes=new Map(),retries=[];
function element(){return {disabled:false,value:'',textContent:'',hidden:false,dataset:{},children:[],setAttribute(k,v){this[k]=v;},append(...v){this.children.push(...v);},replaceChildren(){this.children=[];}};}
const get=id=>{if(!nodes.has(id))nodes.set(id,element());return nodes.get(id);};
let calls=[],pending;
const ctx={document:{getElementById:get,querySelectorAll:()=>retries,createElement:element},
  fetch:async(url,args)=>{calls.push({url,data:JSON.parse(args.body)});if(url==='/session')return {ok:true,json:async()=>({session_id:'fixture-session'})};return new Promise(resolve=>pending=resolve);},
  URL:{revokeObjectURL(){},createObjectURL(){return 'fixture';}},btoa:s=>Buffer.from(s,'binary').toString('base64'),setTimeout,clearTimeout,console};
vm.createContext(ctx);vm.runInContext(fs.readFileSync('src/ui/app.js','utf8'),ctx);
const tick=()=>new Promise(r=>setImmediate(r));
(async()=>{
 await tick(); assert.equal(get('status').textContent,'New conversation ready.');
 let release;vm.runInContext('clip = testClip',Object.assign(ctx,{testClip:{arrayBuffer:()=>new Promise(r=>release=r)}}));
 const retry=element();retries.push(retry);
 const first=get('sendAudio').onclick();get('sendAudio').onclick();
 assert.equal(get('status').textContent,'Processing…');assert.equal(get('sendText').disabled,true);assert.equal(retry.disabled,true);
 assert.equal(get('messages')['aria-busy'],'true');assert.equal(calls.filter(c=>c.url==='/turn').length,0);
 release(new Uint8Array([1,2]).buffer);await tick();
 assert.equal(calls.filter(c=>c.url==='/turn').length,1);
 pending({ok:true,json:async()=>({status:'failed',error:'Gnani local request budget exhausted (20/20 attempts).',agent_result:{reply:'Saved fixture answer'}})});
 await first;await tick();assert.match(get('status').textContent,/budget exhausted/);assert.equal(get('sendText').disabled,false);
 get('text').value='fixture';get('sendText').onclick();await tick();
 pending({ok:false,status:503,json:async()=>({error:'Another turn is processing. Wait for it to finish.'})});
 await tick();assert.match(get('status').textContent,/not processed/);assert.equal(get('messages')['aria-busy'],'false');
 console.log('PASS: busy state, audio conversion double-click, retry disabling, budget error, serialized-turn rejection.');
})().catch(e=>{console.error(e);process.exitCode=1;});
