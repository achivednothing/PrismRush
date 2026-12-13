"""Exercise the two user gestures and failure states without opening site permission dialogs."""
from link import *
def check():
    with browser(ROOT/'extension') as (br,tabs,temp):
        ed=Editor(next(t['webSocketDebuggerUrl'] for t in tabs() if t['url']=='about:blank'))
        ed.call('Runtime.enable');ed.call('Page.navigate',url=BASE+'editor.html');ed.wait('document.body?.dataset.ready==="true"')
        br.call('Browser.setDownloadBehavior',behavior='allow',downloadPath=str(temp))
        ed.eval('''window.requests=[];window.permissions=new Set();window.permit=false;
        chrome.permissions.request=async({origins})=>{requests.push(origins);if(!permit)return false;for(const o of origins) permissions.add(o);return true};
        chrome.permissions.contains=async({origins})=>origins.every(o=>permissions.has(o));
        window.page='''+json.dumps(fixture().decode())+''';window.media='''+json.dumps(base64.b64encode((ROOT/'review/Source.mp4').read_bytes()).decode())+''';
        window.reads=[];window.fetch=async (url,options)=>{
           reads.push(url); if(options.credentials!=='omit')throw Error('credentials');
           const isPage=url.startsWith('https://www.tiktok.com/');
           const r=new Response(isPage?page:Uint8Array.from(atob(media),c=>c.charCodeAt(0)),{headers:{'Content-Type':isPage?'text/html':'video/mp4'}});
           Object.defineProperty(r,'url',{value:url});return r;
        };void(0)''')
        attach(ed,(ROOT/'review/Source.mp4').read_bytes())
        ed.run_flow(PAGE,[]);assert ed.eval('reads.length===0 && nativeRequests.length===0 && document.querySelector("#linkStatus").textContent.includes("declined")')
        ed.eval('permit=true');ed.run_flow(PAGE+'?_t=TRACK&_r=1',[])
        ed.wait('document.querySelector("#linkStatus").dataset.kind==="done"')
        assert ed.eval('requests')==[['https://www.tiktok.com/*'],['https://www.tiktok.com/*']]
        assert ed.eval('reads')==[PAGE] and ed.eval('nativeRequests.length===1')
        assert ed.eval('!document.querySelector("#tiktok").value.includes("TRACK") && document.querySelector("video").src.startsWith("blob:")')
        ed.eval('''window.fetch=async (url,{signal})=>new Promise((resolve,reject)=>signal.addEventListener('abort',()=>reject(Error('Cancelled'))));document.querySelector('#download').click()''')
        ed.wait('!document.querySelector("#cancelLink").hidden');ed.eval('document.querySelector("#cancelLink").click()');ed.wait('document.querySelector("#linkStatus").textContent.includes("cancelled")');assert not ed.errors
        # The editor hands off to Brave before the browser finishes the disk write.
        expected=(ROOT/'review/Source.mp4').read_bytes()
        for _ in range(60):
            saved=list(temp.glob('*.mp4'))
            if len(saved)==1 and saved[0].stat().st_size==len(expected):break
            time.sleep(.1)
        assert len(saved)==1 and saved[0].read_bytes()==expected, 'Expected exactly one completed, unchanged download'
        print('Simulated permissions: denial, page only, one-click native transfer and cancellation passed')
if __name__=='__main__':check()
