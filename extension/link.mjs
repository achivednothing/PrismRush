import {postId,readPost,validMedia} from './source.mjs';

const WWW='https://www.tiktok.com';
const invalid='Paste one TikTok video link, not a profile or search page.';
const maxPage=10_000_000;

// Only explicit video and short share routes. Never fetch a URL supplied as a query parameter.
export function parseLink(text) {
  if (text.length>4096 || /[\u0000-\u001f\\]/.test(text)) throw Error(invalid);
  const count=text.match(/https?:\/\//ig)?.length;
  if (count>1) throw Error('Paste one TikTok link at a time.');
  const single=/(?:^|[\s(\[<“"])(https:\/\/[^\s<>"”]+)/i.exec(text);
  const raw=single?.[1].replace(/[).,!?;\]]+$/,'');
  if (!raw || !/^https:\/\/(?:(?:www|m|vm|vt)\.)?tiktok\.com\//i.test(raw)) throw Error(invalid);
  const url=new URL(raw);
  if (url.pathname !== raw.split(/[?#]/)[0].slice(raw.indexOf('/',8))) throw Error(invalid);
  const id=postId(raw);
  if (id) return {href:WWW+url.pathname.replace(/\/$/,''),id,origins:[WWW+'/*']};
  const mini=['vm.tiktok.com','vt.tiktok.com'].includes(url.hostname);
  const match=mini ? /^\/[A-Za-z0-9_-]{4,80}\/?$/ : /^\/t\/[A-Za-z0-9_-]{4,80}\/?$/;
  if (!match.test(url.pathname)) throw Error(invalid);
  const origin=mini ? url.origin : WWW;
  return {href:origin+url.pathname.replace(/\/?$/,'/'),id:null,origins:[...new Set([origin+'/*',WWW+'/*'])]};
}

async function textOfPage(response) {
  const large='The TikTok page is too large to read. Try another link.';
  if (!response.body || response.status!==200 || !/^text\/html(?:;|$)/i.test(response.headers.get('content-type')||'')) {
    await response.body?.cancel();throw Error('TikTok didn’t return a video page. Try another link.');
  }
  const reader=response.body.getReader(), decoder=new TextDecoder();
  let received=0,html='';
  try {
    while (true) {
      const {value,done}=await reader.read();if (done) break;
      received+=value.byteLength;
      if (received>maxPage) throw Error(large);
      html+=decoder.decode(value,{stream:true});
    }
    return html+decoder.decode();
  } finally {await reader.cancel().catch(()=>{});}
}

export async function resolveLink(link,signal) {
  let response;
  try {
    response=await fetch(link.href,{
      headers:{Accept:'text/html'},credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',
      redirect:link.id ? 'error':'follow',signal:AbortSignal.any([signal,AbortSignal.timeout(25000)])
    });
  } catch {throw Error('Couldn’t open that link. Copy the full TikTok video address from Brave and try again.');}
  const id=postId(response.url);
  if (!id || (link.id && id!==link.id) || new URL(response.url).origin!==WWW) {
    await response.body?.cancel();throw Error('That link did not open a TikTok video. Paste the full post address.');
  }
  const html=await textOfPage(response);signal.throwIfAborted();
  // Template contents remain inert: no scripts run and no media is requested.
  const template=document.createElement('template');
  template.innerHTML=html;
  const doc=template.content;
  for (const tag of ['__UNIVERSAL_DATA_FOR_REHYDRATION__','SIGI_STATE']) {
    const nodes=doc.querySelectorAll('#'+tag);
    if (nodes.length>1 || (nodes.length && nodes[0].localName!=='script')) {
      throw Error('TikTok returned conflicting post details. Try again later.');
    }
  }
  if (!doc.getElementById('__UNIVERSAL_DATA_FOR_REHYDRATION__') && !doc.getElementById('SIGI_STATE')) {
    throw Error('TikTok didn’t share the post details. Try again later.');
  }
  const post=readPost(id,doc,response.url);
  if (!post || !validMedia(post.addr)) throw Error('No permitted MP4 download is available for this post.');
  return {...post,href:parseLink(response.url).href};
}
