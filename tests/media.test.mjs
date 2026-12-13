import test from 'node:test';
import assert from 'node:assert/strict';
import * as api from '../extension/source.mjs';
import {readFileSync} from 'node:fs';
const bytes = new Uint8Array(readFileSync('review/Source.mp4'));
test('reject malformed advertised size, ftyp-only and incomplete media',async()=>{
  for(const size of ['0','invalid','-1','1e3']) await assert.rejects(api.videoBlob(new Response(bytes,{headers:{'Content-Length':size}}),()=>{}));
  for(const short of [bytes.slice(0,32),bytes.slice(0,-100)]) await assert.rejects(api.videoBlob(new Response(short),()=>{}));
  const audioOnly=bytes.slice();const off=Buffer.from(bytes).indexOf('hdlr')+12;assert.equal(Buffer.from(bytes.slice(off,off+4)).toString(),'vide');
  audioOnly.set(new TextEncoder().encode('soun'),off);
  await assert.rejects(api.videoBlob(new Response(audioOnly),()=>{}));
});
test('accept one bounded, complete MP4 response only',async()=>{
  const result=await api.videoBlob?.(new Response(bytes),()=>{},bytes.length);
  assert.equal(result?.type,'video/mp4');
  assert.deepEqual(new Uint8Array(await result.arrayBuffer()),bytes);
  for(const init of [{status:403},{status:206},{headers:{'Content-Type':'text/html'}},{headers:{'Content-Length':'65536'}},{headers:{'Content-Range':'bytes 0-15/17'}}])await assert.rejects(api.videoBlob(new Response(bytes,init),()=>{},128));
  await assert.rejects(api.videoBlob(new Response(bytes),()=>{},15));
  await assert.rejects(api.videoBlob(new Response(new Uint8Array(24)),()=>{},32));
});
