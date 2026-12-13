export function postId(href) {
  try {
    const u = new URL(href);
    if (!['https://www.tiktok.com','https://m.tiktok.com','https://tiktok.com'].includes(u.origin)) return null;
    return /^\/@[\w.-]+\/video\/(\d{10,22})\/?$/.exec(u.pathname)?.[1] ?? null;
  } catch { return null; }
}

// Runs in an isolated world. Keep self-contained: executeScript copies only this function.
export function readPost(id, doc = document, href = location.href) {
  const page = new URL(href);
  const path = /^\/@([\w.-]+)\/video\/(\d{10,22})\/?$/.exec(page.pathname);
  if (!/^https:\/\/(?:(?:www|m)\.)?tiktok\.com$/.test(page.origin) || !path || path[2] !== id) return null;
  for (const tag of ['__UNIVERSAL_DATA_FOR_REHYDRATION__', 'SIGI_STATE']) {
    const text = doc.getElementById(tag)?.textContent;
    if (!text || text.length > 10_000_000) continue;
    let data;
    try { data = JSON.parse(text); } catch { continue; }
    const post = data?.__DEFAULT_SCOPE__?.['webapp.video-detail']?.itemInfo?.itemStruct ?? data?.ItemModule?.[id];
    if (!post || post.id !== id) continue;
    const flags = [post.downloadEnabled, post.canDownload, post.item_control?.can_download,
      post.itemControl?.canDownload, post.video?.downloadEnabled];
    if (post.privateItem !== false || post.secret || post.forFriend || post.isProhibited || post.takeDown ||
        post.imagePost || post.author?.privateAccount !== false || flags.some(x => x != null && x !== true) ||
        post.author.downloadSetting !== 0 || post.author.uniqueId?.toLowerCase() !== path[1].toLowerCase()) return null;
    const link = post.video?.downloadAddr;
    const addr = typeof link === 'string' ? link : link?.urlList?.[0];
    if (!addr || typeof addr !== 'string' || addr.length > 16384) return null;
    return {id, addr, handle:'@' + path[1].slice(0,40)};
  }
  return null;
}

export const LIMIT = 200 * 1024 * 1024;
export const invalid = 'This isn’t a complete MP4. Try a fresh post or choose a saved MP4.';
// Inspect just the box headers, not the media payload. A renamed audio file or
// an aborted response with a valid ftyp alone must not enable Save original.
async function verifyMp4(file) {
  let boxes = 0, video = false, media = false;
  async function walk(start,end,level) {
    for (let at=start; at<end;) {
      if (++boxes>1024 || end-at<8) throw Error(invalid);
      const bytes=new Uint8Array(await file.slice(at,Math.min(end,at+24)).arrayBuffer());
      const view=new DataView(bytes.buffer);
      const type=String.fromCharCode(...bytes.slice(4,8));
      let size=view.getUint32(0), head=8;
      if (size===1) {
        if (bytes.length<16) throw Error(invalid);
        size=Number(view.getBigUint64(8));head=16;
      } else if (!size) size=end-at;
      if (size<head || size>end-at) throw Error(invalid);
      if (at===0 && (type!=='ftyp' || size<head+8)) throw Error(invalid);
      if (level===0 && type==='mdat' && size>head) media=true;
      if (type===['moov','trak','mdia'][level]) await walk(at+head,at+size,level+1);
      if (level===3 && type==='hdlr' && size>=head+12 &&
          await file.slice(at+head+8,at+head+12).text()==='vide') video=true;
      at+=size;
    }
  }
  await walk(0,file.size,0);
  if (!video || !media) throw Error(invalid);
}
export async function checkFile(file) {
  if (!file || file.size < 16 || file.size > LIMIT) throw Error('Choose an MP4 up to 200 MiB.');
  await verifyMp4(file);
  return file;
}

export async function videoBlob(response, progress, limit = LIMIT) {
  const declared = response.headers.get('content-length');
  const size = Number(declared);
  const mime = response.headers.get('content-type')?.split(';')[0].trim().toLowerCase();
  if (response.status !== 200 || !response.body || response.headers.has('content-range') ||
      (declared !== null && (!/^\d+$/.test(declared) || size<16)) ||
      (mime && !['video/mp4','application/mp4','application/octet-stream','binary/octet-stream'].includes(mime))) {
    await response.body?.cancel();
    throw Error('TikTok didn’t return a complete video. Refresh the post or import a saved MP4.');
  }
  const reader = response.body.getReader(), chunks = [];
  let received = 0;
  try {
    if (size > limit) throw Error('This clip exceeds 200 MiB.');
    while (true) {
      const {value,done} = await reader.read();
      if (done) break;
      received += value.byteLength;
      if (received > limit) throw Error('This clip exceeds 200 MiB.');
      chunks.push(value);
      progress(received, size);
    }
    if (size && received !== size) throw Error(invalid);
    return await checkFile(new Blob(chunks,{type:'video/mp4'}));
  } finally { await reader.cancel().catch(()=>{}); }
}

export function validMedia(addr) {
  try {
    const url = new URL(addr);
    return url.protocol === 'https:' && !url.port && !url.username && !url.password && !url.hash &&
      /^(?:[a-z0-9-]+\.)+(tiktok\.com|tiktokcdn\.com|tiktokcdn-us\.com|tiktokcdn-eu\.com|tiktokv\.com)$/.test(url.hostname);
  } catch { return false; }
}
