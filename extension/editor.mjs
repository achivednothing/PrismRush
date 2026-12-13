import {readPost,checkFile,validMedia} from './source.mjs';
import {exportClip,fetchClip} from './bridge.mjs';
import {parseLink,resolveLink} from './link.mjs';

const $ = id => document.getElementById(id);
const player = $('video'), meter = document.querySelector('progress');
let clip, url, remote, job, boosted = true, previewFailed = false;
let linkJob=false, sourceChanged=false;
const linkHint=$('linkStatus').textContent;
function linkMessage(message,kind='') {
  $('linkStatus').textContent=message;
  $('linkStatus').dataset.kind=kind;
}
const controls = () => ({scale: Number(document.querySelector('[name=scale]:checked').value),
  brightness: $('brightness').valueAsNumber, saturation: $('saturation').valueAsNumber});
function status(text,kind='') {
  $('status').textContent = text;
  $('status').dataset.kind = kind;
}
function showProgress(stage,pct) {
  meter.hidden=false;
  if (Number.isFinite(pct)) meter.value=pct; else meter.removeAttribute('value');
  status(stage + (Number.isFinite(pct) ? ` · ${pct}%` : '…'));
}
function refresh() {
  const {scale,brightness,saturation} = controls();
  $('light').textContent = `${brightness}%`;
  $('color').textContent = `${saturation}%`;
  $('peak').textContent = `${brightness*2} nit white`;
  $('before').setAttribute('aria-pressed',String(!boosted));
  $('after').setAttribute('aria-pressed',String(boosted));
  player.style.filter = boosted ? `brightness(${Math.pow(brightness/100,0.30)}) saturate(${saturation/100})` : 'none';
  const w = player.videoWidth, h = player.videoHeight;
  if (w && h) {
    const k = Math.min(scale,3840/Math.max(w,h),2160/Math.min(w,h));
    const even = x => Math.round(x*k/2)*2;
    $('dimensions').textContent = `${even(w)} × ${even(h)}`;
    const time=Number.isFinite(player.duration) ? `${Math.ceil(player.duration)}s` : 'Reading…';
    $('details').textContent = `${w} × ${h} · ${time}`;
  } else $('dimensions').textContent = '4K limit';
  for (const id of ['choose','file','import','load','settings','reset','tiktok','download']) $(id).disabled=!!job;
  $('cancelLink').hidden=!linkJob;
  $('download').hidden=linkJob;
  for (const id of ['before','after']) $(id).disabled = !clip || !w || previewFailed;
  const known = Number.isFinite(player.duration) && player.duration>0;
  const tooLong=player.duration>600;
  $('export').disabled = !!job || !clip || tooLong || (!known && !previewFailed);
  $('export').textContent = tooLong ? 'HDR limit: 10 minutes' : 'Export HDR10';
  $('export').hidden = !!job && !linkJob;
  $('original').disabled = !clip || !!job;
  $('stop').hidden = !job || linkJob;
  if (!job) meter.hidden=true;
}
async function run(action,fromLink=false) {
  if (job) return;
  linkJob=fromLink;
  job = new AbortController();refresh();
  try { await action(job.signal); }
  catch(e) {
    if (fromLink) {
      linkMessage(job.signal.aborted ? 'Download cancelled.' : e.message,job.signal.aborted?'':'bad');
    } else if (e.name==='AlreadySaved') status(e.message,'bad');
    else status(job.signal.aborted ? 'Cancelled.' : e.message, job.signal.aborted ? '' : 'bad');
  }
  finally { job=null;linkJob=false;refresh(); }
}
function prepare(file,name) {
  if (!linkJob) { $('tiktok').value='';linkMessage(linkHint); }
  if (url) URL.revokeObjectURL(url);
  clip=file; url=URL.createObjectURL(clip); remote=null;previewFailed=false;
  $('clip').textContent=name;
  $('empty').hidden = true;player.hidden = false;
  player.muted=true;player.src=url;player.load();boosted=true;
  $('details').textContent='MP4';
  status('Ready. HDR exports go to your Videos folder under PrismRush.');
  refresh();
}
function local(file) {
  if (!file) return;
  sourceChanged=true;
  run(async signal => {
    await checkFile(file);
    if (!signal.aborted) prepare(file,file.name);
  });
}
$('file').onchange = e=>{ local(e.target.files[0]);e.target.value=''; };
$('choose').onclick = $('import').onclick = ()=>$('file').click();
for (const event of ['dragenter','dragover','dragleave','drop']) document.addEventListener(event,e=>{
  e.preventDefault();
  $('stage').classList.toggle('drag',!job && ['dragenter','dragover'].includes(e.type));
  if (event==='drop' && !job) local(e.dataTransfer.files[0]);
});
player.ondurationchange=player.onloadedmetadata=()=>{
  if (player.duration>600) status('Over 10 minutes. Only Save original is available.','bad');
  refresh();
};
player.onerror=()=>{
  if (!clip) return;
  previewFailed=true;player.hidden=true; $('empty').hidden=false;
  $('headline').textContent='Preview unavailable';
  $('hint').textContent='Brave can’t play this format. You can still try exporting it with the local encoder.';
  $('load').hidden=true;$('import').hidden=false;refresh();
};
$('settings').oninput = refresh;
$('reset').onclick = ()=>{
  $('brightness').value=350;$('saturation').value=210;
  document.querySelector('[name=scale][value="2"]').checked=true;boosted=true;refresh();
};
$('before').onclick=()=>{boosted=false;refresh();};
$('after').onclick=()=>{boosted=true;refresh();};
$('stop').onclick = ()=>{ if (job) {status('Cancelling…');job.abort();} };
function saveOriginal(name) {
  const a=document.createElement('a');a.href=url;
  a.download=`PrismRush-original-${name}.mp4`;
  a.click();status('Original sent to Brave downloads.');
}
$('original').onclick = ()=>{ if (clip && !job) saveOriginal(Date.now()); };
$('export').onclick=()=>run(async signal=>{
  player.pause();showProgress('Connecting to local encoder');
  const path=await exportClip(clip,controls(),showProgress,signal);
  status(`Saved to ${path}`,'done');
});
// Toolbar and pasted links use the same local extractor. No TikTok tab or
// media URL is opened; a failed playback download never switches formats.
$('load').onclick=()=>run(async signal=>{
  if (!remote) throw Error('Open a downloadable TikTok post first.');
  const live=await inspectPost(remote.tabId,remote.id);
  signal.throwIfAborted();
  if (!live || live.id!==remote.id || live.handle!==remote.handle || !validMedia(live.addr)) {
    throw Error('This post changed or no longer allows downloads.');
  }
  showProgress('Connecting to yt-dlp');
  const file=await fetchClip(live,showProgress,signal);
  signal.throwIfAborted();
  prepare(file,live.handle+' · TikTok');
});

$('tiktok').oninput=()=>{
  sourceChanged=true;
  $('tiktok').removeAttribute('aria-invalid');linkMessage(linkHint);
};
$('cancelLink').onclick=()=>{if(linkJob) job?.abort();};
$('pasteForm').onsubmit=event=>{
  event.preventDefault();
  if (job) return;
  sourceChanged=true;
  let link;
  try { link=parseLink($('tiktok').value); }
  catch(e) {
    linkMessage(e.message,'bad');$('tiktok').setAttribute('aria-invalid','true');$('tiktok').focus();return;
  }
  $('tiktok').removeAttribute('aria-invalid');
  run(async signal=>{
    if (!globalThis.chrome?.permissions?.request) throw Error('Open PrismRush from the Brave extensions toolbar to download links.');
    linkMessage('Checking the public post…');
    const granted=await chrome.permissions.request({origins:link.origins});
    signal.throwIfAborted();
    if (!granted) throw Error('Site permission declined. Click Download MP4 to try again.');
    const post=await resolveLink(link,signal);
    signal.throwIfAborted();
    linkMessage('Connecting to yt-dlp…');
    const file=await fetchClip(post,(stage,pct)=>linkMessage(Number.isFinite(pct)?`${stage} · ${pct}%`:`${stage}…`),signal);
    signal.throwIfAborted();
    prepare(file,post.handle+' · TikTok');
    saveOriginal(`${post.id}-${Date.now()}`);
    $('tiktok').value=link.href;
    $('tiktok').scrollLeft=0;
    status('HDR exports go to your Videos folder under PrismRush.');
    linkMessage('MP4 sent to Brave downloads. Choose Export HDR10 for a boosted copy.','done');
  },true);
};
async function inspectPost(tabId,id) {
  try {
    const [frame]=await chrome.scripting.executeScript({target:{tabId},func:readPost,args:[id]});
    return frame.result;
  } catch { return null; }
}
async function initialize() {
  const ref = /^#(\d+)\/(\d{10,22})$/.exec(location.hash);
  if (!ref) return;
  const result=await inspectPost(Number(ref[1]),ref[2]);
  if (sourceChanged || clip || job) return;
  if (!result || result.id!==ref[2] || !validMedia(result.addr)) {
    $('headline').textContent='No download link';
    $('hint').textContent='This post didn’t offer a direct download. Refresh its page and try again, or open an MP4 you have permission to use.';
    return;
  }
  remote={...result,tabId:Number(ref[1])};
  $('clip').textContent=result.handle+' · TikTok';
  $('tiktok').value=`https://www.tiktok.com/${result.handle}/video/${result.id}`;
  $('headline').textContent='TikTok clip found';
  $('hint').textContent='Load the playback MP4 with yt-dlp to preview it or save a copy.';
  $('import').hidden=true;$('load').hidden=false;
}
await initialize();refresh();document.body.dataset.ready='true';
