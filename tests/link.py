"""Exercise the editor's pasted-link form through real Brave; no connection to TikTok."""
from brave import *
from post import ID,PAGE,ADDR,bridge
from download_fixture import attach
import hashlib

class Editor(CDP):
    def run_flow(self,text,steps,key=False):
        self.eval('''(()=>{const input=document.querySelector('#tiktok');input.focus();input.select()})()''')
        self.call('Input.insertText',text=text)
        self.n+=1
        method,params=('Input.dispatchKeyEvent',dict(type='keyDown',key='Enter',windowsVirtualKeyCode=13,code='Enter',text='\r')) if key else ('Runtime.evaluate',dict(expression='document.querySelector("#download").click()',userGesture=True))
        self.ws.send(json.dumps(dict(id=self.n,method=method,params=params)))
        for expected,code,mime,payload in steps:
            while True:
                try: pkt=json.loads(self.ws.recv(timeout=5))
                except TimeoutError:
                    raise AssertionError(('No request',expected,self.eval('[document.activeElement.id,document.querySelector("#tiktok").value,document.querySelector("#linkStatus").textContent,document.querySelector("#download").disabled]'),self.errors))
                if pkt.get('method')=='Runtime.exceptionThrown':raise AssertionError(pkt['params']['exceptionDetails']['text'])
                if pkt.get('method')=='Fetch.requestPaused':break
            p=pkt['params'];req=p['request'];assert req['url']==expected,req['url'][:70]
            assert all(k.lower() not in ('cookie','referer') for k in req['headers'])
            headers=[{'name':'Content-Type','value':mime}]
            if code==302:headers.append({'name':'Location','value':payload});payload=b''
            headers.append({'name':'Content-Length','value':str(len(payload))})
            self.n+=1
            self.ws.send(json.dumps(dict(id=self.n,method='Fetch.fulfillRequest',params=dict(requestId=p['requestId'],responseCode=code,responseHeaders=headers,body=base64.b64encode(payload).decode()))))
        if key:self.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',windowsVirtualKeyCode=13,code='Enter')
        self.wait('!document.querySelector("#download").disabled')

def fixture(allowed=True):
    item={'id':ID,'video':{'downloadAddr':ADDR},'privateItem':False,'author':{'uniqueId':'prism_fixture','privateAccount':False,'downloadSetting':0 if allowed else 3}}
    data={'__DEFAULT_SCOPE__':{'webapp.video-detail':{'itemInfo':{'itemStruct':item}}}}
    return ('<!doctype html><script>window.injected=true</script><script type="application/json" id="__UNIVERSAL_DATA_FOR_REHYDRATION__">'+json.dumps(data)+'</script>').encode()

def check():
    with tempfile.TemporaryDirectory(dir=SCRATCH) as scratch:
        ext=Path(scratch)/'extension';shutil.copytree(ROOT/'extension',ext)
        manifest=json.loads((ext/'manifest.json').read_text(encoding='utf-8'));manifest['host_permissions']=['https://www.tiktok.com/*','https://vm.tiktok.com/*'];(ext/'manifest.json').write_text(json.dumps(manifest),encoding='utf-8')
        with browser(ext) as (br,tabs,temp):
            ed=Editor(next(t['webSocketDebuggerUrl'] for t in tabs() if t['url']=='about:blank'))
            ed.call('Runtime.enable');ed.call('Page.enable')
            ed.call('Emulation.setDeviceMetricsOverride',width=1400,height=920,deviceScaleFactor=1,mobile=False)
            ed.call('Page.navigate',url=BASE+'editor.html');ed.wait('document.body?.dataset.ready==="true"')
            assert ed.eval('!!document.querySelector("#tiktok")?.offsetWidth && document.querySelector("#download")?.textContent.includes("Download MP4")'), 'Missing visible TikTok link field and Download MP4 button'
            ed.snap('Paste-link.png');br.call('Browser.setDownloadBehavior',behavior='allow',downloadPath=str(temp))
            ed.call('Fetch.enable',patterns=[dict(urlPattern='https://*')])
            mp4=(ROOT/'review/Source.mp4').read_bytes();post=(PAGE,200,'text/html',fixture());attach(ed,mp4)
            ed.run_flow(PAGE+'?share=tracking',[post]);ed.wait('document.querySelector("video").readyState>=2 && !document.querySelector("#export").disabled')
            assert ed.eval('nativeRequests')==[{'type':'download','handle':'@prism_fixture','id':ID}]
            for i in range(60):
                out=list(temp.glob('*.mp4'))
                if out and out[0].stat().st_size==len(mp4):break
                time.sleep(.1)
            assert len(out)==1 and out[0].read_bytes()==mp4, 'Downloaded original is not identical or was duplicated'
            assert not ed.eval('Boolean(window.injected)');print('Brave: pasted URL -> validated original, SHA256',hashlib.sha256(mp4).hexdigest());ed.snap('Link-ready.png')
            bridge(ed);attach(ed,mp4)
            old=ed.eval('document.querySelector("video").src')
            ed.run_flow('https://example.com/@someone/video/'+ID,[]);assert ed.eval('document.querySelector("#linkStatus").textContent.includes("TikTok")')
            ed.run_flow(PAGE,[(PAGE,200,'text/html',fixture(False))]);assert ed.eval('document.querySelector("#linkStatus").dataset.kind==="bad"')
            ed.run_flow(PAGE,[(PAGE,200,'text/html',fixture()+fixture(False))]);assert ed.eval('document.querySelector("#linkStatus").textContent.includes("conflicting")')
            assert old==ed.eval('document.querySelector("video").src');assert len(list(temp.glob('*.mp4')))==1
            short='https://vm.tiktok.com/ZMxyz1234/'
            ed.run_flow('Watch this on TikTok! ('+short+').',[(short,302,'text/html',PAGE),post],key=True)
            for i in range(60):
                out=list(temp.glob('*.mp4'))
                if len(out)==2 and all(f.stat().st_size==len(mp4) for f in out):break
                time.sleep(.1)
            assert len(out)==2 and all(f.read_bytes()==mp4 for f in out),('Short-link Enter save failed',[(f.name,f.stat().st_size) for f in out],ed.eval('document.querySelector("#linkStatus").textContent'),ed.errors)
            ed.call('Emulation.setDeviceMetricsOverride',width=360,height=800,deviceScaleFactor=1,mobile=True)
            ed.eval('document.querySelector("#tiktok").value='+json.dumps(PAGE+'?tracking='+'x'*1800))
            assert ed.eval('''(()=>{const b=document.querySelector('#download').getBoundingClientRect();return b.width>100 && b.height>=44 && b.left>=0 && b.right<=innerWidth})()''')
            time.sleep(.2);assert ed.eval('document.documentElement.scrollWidth<=innerWidth');assert not ed.errors,ed.errors
            print('Brave: short-link redirect + Enter, blocked download, invalid host, prior clip kept, 360px layout passed')
if __name__=='__main__':check()
