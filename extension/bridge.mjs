import {checkFile,LIMIT} from './source.mjs';
const HOST = 'local.prismrush.encoder';
const CHUNK = 192 * 1024;
const setup = 'Encoder not connected. Run Windows encoder setup, then try again.';

export function fetchClip(post,progress,signal,open=name=>chrome.runtime.connectNative(name)) {
  return new Promise((resolve,reject)=>{
    let port,timer,closed=false,expected=0,received=0;
    const chunks=[];
    const offline='The PrismRush helper is unavailable. Check Windows setup and yt-dlp.';
    function finish(error,blob) {
      if (closed) return;
      closed=true;clearTimeout(timer);signal.removeEventListener('abort',cancel);
      try {port?.disconnect();} catch {}
      if (error) reject(Error(error));else resolve(checkFile(blob));
    }
    function cancel() {
      try {port?.postMessage({type:'cancel'});} catch {}
      finish('Download cancelled.');
    }
    function arm(ms) {
      clearTimeout(timer);timer=setTimeout(()=>finish('yt-dlp timed out. Try the link again.'),ms);
    }
    if (signal.aborted) return cancel();
    try {port=open(HOST);} catch {return finish(offline);}
    signal.addEventListener('abort',cancel,{once:true});
    port.onDisconnect.addListener(()=>{void globalThis.chrome?.runtime?.lastError;finish(offline);});
    port.onMessage.addListener(msg=>{
      if (closed) return;
      try {
        if (msg.type==='error') return finish(msg.message || 'yt-dlp failed.');
        if (msg.type==='fetching' && !expected) {progress('Downloading with yt-dlp',NaN);return;}
        if (msg.type==='file' && !expected) {
          if (msg.id!==post.id || msg.format!=='play') return finish('Unexpected video or format. Watermarked copies are not accepted.');
          if (!Number.isSafeInteger(msg.bytes) || msg.bytes<16 || msg.bytes>LIMIT) return finish('MP4 is incomplete or exceeds 200 MiB.');
          expected=msg.bytes;
        } else if (msg.type==='data' && expected && msg.offset===received && typeof msg.data==='string' && msg.data.length<=262144) {
          const raw=atob(msg.data);
          if (!raw.length || received+raw.length>expected) return finish('Invalid MP4 transfer.');
          const part=new Uint8Array(raw.length);
          for(let i=0;i<raw.length;i++) part[i]=raw.charCodeAt(i);
          chunks.push(part);received+=raw.length;
          progress('Loading MP4',Math.floor(100*received/expected));
        } else if (msg.type==='complete' && expected && expected===received) {
          return finish(null,new Blob(chunks,{type:'video/mp4'}));
        } else return finish('Incomplete or unexpected MP4 transfer.');
        arm(30000);
        if (received<expected) port.postMessage({type:'next'});
      } catch {finish('Could not read the MP4 from the local helper.');}
    });
    arm(225000);
    try {port.postMessage({type:'download',id:post.id,handle:post.handle});}catch {finish(offline);}
  });
}

export function exportClip(file, settings, progress, signal, open = name => chrome.runtime.connectNative(name)) {
  return new Promise((resolve, reject) => {
    let sent = 0, closed = false, started = false, ending = false, timer, port;
    function finish(error, path) {
      if (closed) return;
      closed = true;
      clearTimeout(timer);
      signal.removeEventListener('abort',cancel);
      port?.disconnect();
      if (error) reject(error instanceof Error ? error : Error(error)); else resolve(path);
    }
    function cancel() {
      try { port.postMessage({type:'cancel'}); } catch { return finish('Export cancelled.'); }
      clearTimeout(timer);
      timer = setTimeout(()=>finish('Export cancelled.'),5000);
    }
    function arm(ms) {
      clearTimeout(timer);
      timer = setTimeout(()=>finish('Encoder timed out. Check setup and try again.'),ms);
    }
    async function next() {
      progress('Transferring', Math.floor(100 * sent / file.size));
      if (sent === file.size) {
        ending = true;
        progress('Encoding',0);
        arm(7_500_000); // Two 30s probes + 2h encode, with headroom for disk IO.
        port.postMessage({type:'end'});
        return;
      }
      const part = new Uint8Array(await file.slice(sent,sent+CHUNK).arrayBuffer());
      if (closed || signal.aborted) return;
      let text = '';
      for (let i=0; i<part.length; i+=8192) text += String.fromCharCode(...part.subarray(i,i+8192));
      sent += part.length;
      arm(30000);
      port.postMessage({type:'chunk',data:btoa(text)});
    }
    if (signal.aborted) return finish('Export cancelled.');
    try { port = open(HOST); } catch { return finish(setup); }
    signal.addEventListener('abort',cancel,{once:true});
    port.onDisconnect.addListener(()=>{
      void globalThis.chrome?.runtime?.lastError;
      finish(signal.aborted ? 'Export cancelled.' : started ? 'Encoder disconnected. Check disk space and try again.' : setup);
    });
    port.onMessage.addListener(msg=>{
      if (closed) return;
      if (msg.type === 'error') return finish(msg.message || 'Encoding failed.');
      // File.Move is the commit point. If it won the race, identify the saved file.
      if (msg.type === 'done' && ending && msg.path) {
        if (signal.aborted) {
          const warning=Error(`Cancel arrived after the file was saved to ${msg.path}`);
          warning.name='AlreadySaved';return finish(warning);
        }
        return finish(null,msg.path);
      }
      if (signal.aborted) return;
      if (msg.type === 'progress' && ending) return progress('Encoding',msg.percent);
      if ((!started && msg.type === 'ready') || (started && !ending && msg.type === 'ack' && msg.received === sent)) {
        started = true;
        next().catch(()=>finish('Could not send this clip to the encoder.'));
      } else finish('Unexpected encoder reply. Run setup again.');
    });
    arm(15000);
    try { port.postMessage({type:'start',bytes:file.size,scale:settings.scale,brightness:settings.brightness,saturation:settings.saturation}); }
    catch { finish(setup); }
  });
}
