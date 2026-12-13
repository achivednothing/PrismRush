import test from 'node:test';
import assert from 'node:assert/strict';
import {exportClip} from '../extension/bridge.mjs';

test('a cancel racing a commit warns about the saved file instead of silently reporting success', async()=>{
  let listener, committed=false;
  const controller=new AbortController();
  const open=()=>({onMessage:{addListener:fn=>listener=fn},onDisconnect:{addListener:()=>{}},disconnect:()=>{},postMessage:m=>queueMicrotask(()=>{
    if(m.type==='start')listener({type:'ready'});
    if(m.type==='chunk')listener({type:'ack',received:32});
    if(m.type==='end'){
      controller.abort();committed=true;listener({type:'done',path:'saved-fixture.mp4'});
    }
  })});
  await assert.rejects(exportClip(new Blob([new Uint8Array(32)]),{scale:2,brightness:350,saturation:210},()=>{},controller.signal,open),e=>e.name==='AlreadySaved' && e.message.includes('saved-fixture.mp4'));
  assert.ok(committed);
});
