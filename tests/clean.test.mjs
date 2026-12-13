import test from 'node:test';
import assert from 'node:assert/strict';
import * as bridge from '../extension/bridge.mjs';
import fs from 'node:fs';
const post={id:'6718335390845095173',handle:'@prism_fixture',addr:'https://example.invalid/signed'};
const bytes=fs.readFileSync('review/Source.mp4');
function transport(format,events) {
  let receive,offset=0;
  return name=>({onMessage:{addListener:fn=>receive=fn},onDisconnect:{addListener:()=>{}},disconnect(){events.push('closed')},postMessage(msg){
    events.push(msg);
    queueMicrotask(()=>{
      if(msg.type==='download') {
        receive({type:'fetching'});receive({type:'file',id:post.id,format,bytes:bytes.length});return;
      }
      if(msg.type==='next'){
        const start=offset,part=bytes.subarray(start,start+65536);offset+=part.length;
        receive({type:'data',offset:start,data:part.toString('base64')});
        if(offset===bytes.length)receive({type:'complete'});
      }
    });
  }});
}
test('pull play media via native host with only a numeric ID and handle',async()=>{
  const events=[];
  const file=await bridge.fetchClip?.(post,()=>{},new AbortController().signal,transport('play',events));
  assert.equal(file?.size,bytes.length);assert.deepEqual(Buffer.from(await file.arrayBuffer()),bytes);
  assert.deepEqual(events[0],{type:'download',id:post.id,handle:post.handle});assert.equal(events.at(-1),'closed');
});
test('never accept a watermarked download variant as a fallback',async()=>{
  assert.equal(typeof bridge.fetchClip,'function');const events=[];
  await assert.rejects(bridge.fetchClip(post,()=>{},new AbortController().signal,transport('download',events)),/format|watermark/i);
  assert.equal(events.length,2);
});
