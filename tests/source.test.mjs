import test from 'node:test';
import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
const api = existsSync('extension/source.mjs') ? await import('../extension/source.mjs') : {};
const id='6718335390845095173', href=`https://www.tiktok.com/@demo/video/${id}?lang=en`;
const addr='https://v16-webapp-prime.tiktok.com/video/1?Signature=example';
const video={downloadAddr:addr,playAddr:'https://v16.tiktokcdn.com/stream'};
const item={id,video,privateItem:false,author:{uniqueId:'demo',privateAccount:false,downloadSetting:0}};
function scan(data=item,url=href,legacy=false){
  const obj=legacy?{ItemModule:{[id]:data}}:{__DEFAULT_SCOPE__:{'webapp.video-detail':{itemInfo:{itemStruct:data}}}};
  const doc={getElementById:name=>name===(legacy?'SIGI_STATE':'__UNIVERSAL_DATA_FOR_REHYDRATION__')?{textContent:JSON.stringify(obj)}:null};
  return api.readPost?.(id,doc,url) ?? null;
}
test('current post uses the creator download, not the live playback link',()=>{
  assert.deepEqual(scan(),{id,addr,handle:'@demo'});
  assert.deepEqual(scan(item,href,true),scan());
  assert.equal(scan({...item,video:{playAddr:addr}}),null);
  assert.equal(scan({...item,author:{uniqueId:'demo'}}),null);
  assert.equal(scan({...item,author:{privateAccount:false,downloadSetting:3}}),null);
  assert.equal(scan({...item,author:{...item.author,privateAccount:true}}),null);
  assert.equal(scan({...item,privateItem:undefined}),null);
  assert.equal(scan({...item,author:{...item.author,uniqueId:'other'}}),null);
  assert.equal(scan({...item,id:'7800000000000000000'}),null);
  assert.equal(scan(item,href.replace(id,'7800000000000000000')),null);
  for(const flags of [{secret:true},{privateItem:true},{forFriend:true},{item_control:{can_download:false}},{downloadEnabled:false},{author:{downloadSetting:3}},{isProhibited:true},{imagePost:{}}])assert.equal(scan({...item,...flags}),null);
});
test('stale hydration falls back only to matching legacy metadata; explicit denial wins',()=>{
  function dual(a,b) {
    const doc={getElementById:name=>({textContent:JSON.stringify(name==='SIGI_STATE'?{ItemModule:{[id]:b}}:{__DEFAULT_SCOPE__:{'webapp.video-detail':{itemInfo:{itemStruct:a}}}})})};
    return api.readPost(id,doc,href);
  }
  assert.deepEqual(dual({...item,id:'7800000000000000000'},item),scan());
  assert.equal(dual({...item,downloadEnabled:false},item),null);
  assert.equal(dual({...item,id:undefined},{...item,id:undefined}),null);
});
test('URLs use exact HTTPS host boundaries and current post IDs',()=>{
  assert.equal(api.postId?.(href),id);
  for(const u of ['https://tiktok.com.evil.example/@me/video/'+id,'http://www.tiktok.com/@me/video/'+id,'https://www.tiktok.com/foryou', 'chrome://extensions/'])assert.equal(api.postId(u),null);
  assert.equal(api.validMedia?.(addr),true);
  assert.equal(api.validMedia('https://tiktokcdn.com/example.mp4'),false);
  for(const u of ['blob:https://www.tiktok.com/a','https://badtiktok.com/b','https://tiktokcdn.com.example.com/a','https://x@v.tiktok.com/a','https://v.tiktok.com:44/a','data:foo','https://localhost/a','http://v.tiktokcdn.com/a']) assert.equal(api.validMedia(u),false);
});
