"""Launch only a disposable Brave profile. CDP exercises the installed browser, without registry access."""
import base64, json, os, shutil, subprocess as sub, tempfile, time, urllib.request, contextlib
from pathlib import Path
from websockets.sync.client import connect
ROOT=Path(__file__).resolve().parents[1]
BASE='chrome-extension://memknhdihefpeohojahjhgdiamjfeedb/'
BRAVE=Path(os.environ.get('BRAVE_EXE',Path(os.environ['ProgramFiles'])/'BraveSoftware/Brave-Browser/Application/brave.exe'))
SCRATCH=Path(os.environ.get('PRISMRUSH_TEST_TMP',ROOT/'.test-temp'))
SCRATCH.mkdir(exist_ok=True,parents=True)
(ROOT/'review').mkdir(exist_ok=True)
class CDP:
    def __init__(self,url):
        self.ws=connect(url,proxy=None,max_size=20000000);self.n=0;self.errors=[]
    def call(self,op,**params):
        self.n+=1;self.ws.send(json.dumps(dict(id=self.n,method=op,params=params)))
        while True:
            pkt=json.loads(self.ws.recv(timeout=15))
            if pkt.get('method')=='Runtime.exceptionThrown':self.errors.append(pkt['params']['exceptionDetails']['text'])
            if pkt.get('id')==self.n:
                assert 'error' not in pkt,pkt.get('error');return pkt['result']
    def eval(self,exp):
        reply=self.call('Runtime.evaluate',expression=exp,returnByValue=True,awaitPromise=True,userGesture=True)
        assert 'exceptionDetails' not in reply,reply
        return reply['result'].get('value')
    def wait(self,exp):
        for _ in range(80):
            if self.eval(exp):return
            time.sleep(.1)
        raise AssertionError((exp,self.eval('document.body.innerText'),self.errors))
    def snap(self,name):
        (ROOT/'review'/name).write_bytes(base64.b64decode(self.call('Page.captureScreenshot',format='png')['data']))

@contextlib.contextmanager
def browser(ext):
    with tempfile.TemporaryDirectory(dir=SCRATCH,prefix='prism-brave-',ignore_cleanup_errors=True) as profile:
        proc=sub.Popen([str(BRAVE),'--headless=new','--no-first-run','--no-default-browser-check','--disable-sync','--disable-background-networking','--disable-component-update','--user-data-dir='+profile,'--remote-debugging-port=0','--disable-extensions-except='+str(ext),'--load-extension='+str(ext),'about:blank'],stdout=sub.DEVNULL,stderr=sub.DEVNULL)
        browser=None
        try:
            portfile=Path(profile)/'DevToolsActivePort'
            for i in range(100):
                if portfile.exists():break
                time.sleep(.1)
            port,socket=portfile.read_text().splitlines()[:2]
            browser=CDP(f'ws://127.0.0.1:{port}'+socket)
            def tabs():return json.load(urllib.request.urlopen('http://127.0.0.1:'+port+'/json/list'))
            for _ in range(60):
                if any(t['url'].startswith(BASE) for t in tabs()):break
                time.sleep(.1)
            else:raise AssertionError(('MV3 worker not loaded',[(t['type'],t['url'][:90]) for t in tabs()]))
            yield browser,tabs,Path(profile)
        finally:
            if browser:
                with contextlib.suppress(Exception):browser.call('Browser.close')
            try:proc.wait(6)
            except sub.TimeoutExpired:proc.terminate();proc.wait(6)

def check():
    assert (ROOT/'extension/manifest.json').exists(),'No loadable Brave extension for the editor test'
    with browser(ROOT/'extension') as (br,tabs,temp):
        page=CDP(next(t['webSocketDebuggerUrl'] for t in tabs() if t['url']=='about:blank'))
        page.call('Runtime.enable');page.call('Page.enable')
        page.call('Emulation.setDeviceMetricsOverride',width=1220,height=820,deviceScaleFactor=1,mobile=False)
        page.call('Page.navigate',url=BASE+'editor.html');page.wait('document.querySelector("#file")!==null')
        page.wait('document.body.dataset.ready==="true"');page.snap('Start.png')
        page.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        assert page.eval('''(()=>{const el=document.querySelector('#import'),r=el.getBoundingClientRect(),s=document.querySelector('#stage').getBoundingClientRect();return r.top>=s.top && r.bottom<=s.bottom && document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el})()''')
        page.call('Emulation.setDeviceMetricsOverride',width=1220,height=820,deviceScaleFactor=1,mobile=False)
        assert page.eval('document.querySelector("#export").disabled')
        doc=page.call('DOM.getDocument')['root']['nodeId'];inp=page.call('DOM.querySelector',nodeId=doc,selector='#file')['nodeId']
        page.call('DOM.setFileInputFiles',nodeId=inp,files=[str(ROOT/'review/Source.mp4')])
        page.wait('!document.querySelector("#export").disabled && document.querySelector("video").readyState>=2')
        page.wait('document.body.innerText.includes("540 × 960")');page.snap('Editor.png')
        page.eval('document.querySelector("#before").click()');assert page.eval('document.querySelector("#before").getAttribute("aria-pressed")==="true"')
        page.eval('document.querySelector("#after").click();document.querySelector("#brightness").focus()');
        page.call('Input.dispatchKeyEvent',type='keyDown',key='ArrowLeft',code='ArrowLeft',windowsVirtualKeyCode=37)
        page.call('Input.dispatchKeyEvent',type='keyUp',key='ArrowLeft',code='ArrowLeft',windowsVirtualKeyCode=37)
        assert page.eval('document.querySelector("#brightness").valueAsNumber<350')
        # Never route a test export to a user's installed native encoder. Use a deliberately absent host.
        page.eval('''const connectTest=chrome.runtime.connectNative.bind(chrome.runtime);chrome.runtime.connectNative=()=>connectTest('local.prismrush.test_missing_host');document.querySelector('#reset').click();document.querySelector('#export').click()''')
        page.wait('document.querySelector("#status").textContent.includes("setup")');assert page.eval('!document.querySelector("#export").disabled')
        page.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        time.sleep(.25);assert page.eval('document.documentElement.scrollWidth<=innerWidth');page.snap('Narrow.png')
        page.eval('''window.v=document.querySelector('video');Object.defineProperty(v,'duration',{configurable:true,value:NaN});v.dispatchEvent(new Event('durationchange'));document.querySelector('#reset').click()''')
        assert page.eval('document.querySelector("#export").disabled'), 'Export active before valid metadata'
        page.eval('''Object.defineProperty(v,'duration',{configurable:true,value:600.2});v.dispatchEvent(new Event('durationchange'));''')
        assert page.eval('document.querySelector("#export").disabled && document.querySelector("#details").textContent.includes("601s")')
        page.eval('''delete v.duration;v.dispatchEvent(new Event('durationchange'));document.querySelector('#export').click();v.dispatchEvent(new Event('error'))''')
        page.wait('document.querySelector("#headline").textContent.includes("Preview unavailable") && !document.querySelector("#export").disabled')
        assert not page.errors,page.errors;print('Brave MV3: editor, MP4, controls, missing-host recovery, narrow layout passed')
if __name__=='__main__':check()
