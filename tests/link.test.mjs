import test from 'node:test';
import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
const api=existsSync('extension/link.mjs') ? await import('../extension/link.mjs') : {};
const canonical='https://www.tiktok.com/@prism_fixture/video/6718335390845095173';
test('one TikTok URL in share text, never pick a link when two are present',()=>{
  const text='Watch this on TikTok! (https://vm.tiktok.com/ZMxyz1234/?x=1).';
  assert.equal(api.parseLink(text).href,'https://vm.tiktok.com/ZMxyz1234/');
  assert.equal(api.parseLink(`Video: ${canonical}.`).href,canonical);
  for(const s of [text+' '+canonical,canonical+' '+text,canonical+' https://example.com/',`https://example.com/u?url=${canonical}`])assert.throws(()=>api.parseLink(s),/TikTok/);
});
test('canonical post, mobile and short links lose tracking parameters without losing long IDs',()=>{
  assert.equal(api.parseLink?.('  '+canonical+'?share=123#tracking  ')?.href,canonical);
  for(const name of ['tiktok.com','m.tiktok.com','www.tiktok.com']) {
    const link=api.parseLink(canonical.replace('www.tiktok.com',name));
    assert.equal(link.href,canonical);assert.equal(link.id,'6718335390845095173');
    assert.deepEqual(link.origins,['https://www.tiktok.com/*']);
  }
  for(const name of ['vm','vt']) {
    const raw=`https://${name}.tiktok.com/ZMxyz1234/`;
    assert.deepEqual(api.parseLink(raw+'?t=abc'),{href:raw,id:null,origins:[`https://${name}.tiktok.com/*`,'https://www.tiktok.com/*']});
  }
  assert.equal(api.parseLink('https://www.tiktok.com/t/ZTxyz1234/?share=example').href,'https://www.tiktok.com/t/ZTxyz1234/');
});
test('reject nonpost, insecure, ambiguous or disguised links before requesting permission',()=>{
  assert.equal(typeof api.parseLink,'function');
  for(const link of ['',canonical+' '+canonical,'https://www.tiktok.com/@demo','https://www.tiktok.com/login',canonical.replace('www.','www.bad.'),canonical.replace('www.','me@www.'),canonical.replace('https','http'),canonical.replace('.com/','.com:444/'),canonical.replace('www','ww\nw'),canonical.replace('.com/','.com/../'),'javascript:alert(1)','https://vm.tiktok.com/x/y/z','https://tiktok.com.evil.example/t/Z1234567/'])assert.throws(()=>api.parseLink(link),/TikTok/);
});
