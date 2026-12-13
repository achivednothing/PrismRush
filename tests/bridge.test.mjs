import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {spawn} from 'node:child_process';
import {EventEmitter} from 'node:events';
import {join} from 'node:path';
const api=fs.existsSync('extension/bridge.mjs') ? await import('../extension/bridge.mjs') : {};
test('extension streams a multi-chunk MP4 into the compiled encoder and receives a verified file',async t=>{
  const file=new Blob([fs.readFileSync('review/Source.mp4'),new Uint8Array(211000)]);
  assert.equal(typeof api.exportClip,'function','missing export path');
  const temp=process.env.PRISMRUSH_TEST_TMP || join(process.cwd(),'.test-temp');
  fs.mkdirSync(temp,{recursive:true});
  const root=fs.mkdtempSync(join(temp,'prism-integration-'));
  t.after(()=>fs.rmSync(root,{recursive:true,maxRetries:4,retryDelay:200}));
  const locate=key=>process.env.PATH.split(';').map(d=>join(d,key+'.exe')).find(f=>fs.existsSync(f));
  const exe=join(root,'PrismRush.exe');fs.copyFileSync('native/PrismRush.exe',exe);
  fs.writeFileSync(join(root,'tools.json'),JSON.stringify({ffmpeg:locate('ffmpeg'),ffprobe:locate('ffprobe'),output:root}));
  let count=0;
  const open=name=>{
    assert.equal(name,'local.prismrush.encoder');
    const child=spawn(exe,['chrome-extension://memknhdihefpeohojahjhgdiamjfeedb/'],{cwd:root,windowsHide:true});
    const bus=new EventEmitter();let buffer=Buffer.alloc(0);
    child.stdout.on('data',data=>{buffer=Buffer.concat([buffer,data]);while(buffer.length>=4 && buffer.length>=4+buffer.readUInt32LE()){
      const end=4+buffer.readUInt32LE(),msg=JSON.parse(buffer.subarray(4,end));buffer=buffer.subarray(end);bus.emit('msg',msg);
    }});
    child.on('exit',()=>bus.emit('exit'));
    return {onMessage:{addListener:fn=>bus.on('msg',fn)},onDisconnect:{addListener:fn=>bus.on('exit',fn)},disconnect:()=>child.stdin.end(),postMessage:msg=>{
      if(msg.type==='chunk')count++;
      const data=Buffer.from(JSON.stringify(msg)),head=Buffer.alloc(4);head.writeUInt32LE(data.length);child.stdin.write(Buffer.concat([head,data]));
    }};
  };
  const events=[];
  const path=await api.exportClip(file,{scale:2,brightness:350,saturation:210},(stage,pct)=>events.push([stage,pct]),new AbortController().signal,open);
  assert.ok(count>=2);assert.ok(fs.statSync(path).size>5000);assert.ok(events.some(e=>e[0]==='Encoding'));
});
