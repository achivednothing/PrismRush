"""Intercept the video page and media response in headless Brave; never contact TikTok.
Use the real toolbar and activeTab grant plus a controlled native transport.
"""
from brave import *
import hashlib
from native import Host, probe
from download_fixture import attach
ID='6718335390845095173'
PAGE=f'https://www.tiktok.com/@prism_fixture/video/{ID}'
ADDR='https://v16-webapp-prime.tiktok.com/prism-fixture.mp4'

def serve(client,expression,url,content,mime):
    client.call('Fetch.enable',patterns=[dict(urlPattern='*')])
    client.n+=1; tag=client.n
    method,params=expression
    client.ws.send(json.dumps(dict(id=tag,method=method,params=params)))
    while True:
        event=json.loads(client.ws.recv(timeout=10))
        if event.get('method')!='Fetch.requestPaused':continue
        p=event['params'];assert p['request']['url']==url,p['request']['url'][:70]
        client.call('Fetch.fulfillRequest',requestId=p['requestId'],responseCode=200,responseHeaders=[{'name':'Content-Type','value':mime},{'name':'Content-Length','value':str(len(content))}],body=base64.b64encode(content).decode())
        client.call('Fetch.disable');return

def bridge(ed):
    # Test relay only: keep native host discovery and the registry untouched.
    with tempfile.TemporaryDirectory(dir=SCRATCH) as scratch:
        h=Host(scratch)
        try:
            ed.eval('''(()=>{ window.testFrames=[]; chrome.runtime.connectNative=name=>{
              if (name!=='local.prismrush.encoder') throw Error('wrong host');
              return {onMessage:{addListener:cb=>window.deliver=cb},onDisconnect:{addListener:()=>{}},
                postMessage:m=>testFrames.push(m),disconnect:()=>{}};
            };document.querySelector('#export').click()})()''')
            while True:
                ed.wait('testFrames.length>0');msg=ed.eval('testFrames.shift()');h.send(**msg)
                while True:
                    ack=h.read();ed.eval('deliver('+json.dumps(ack)+')');assert ack['type']!='error',ack
                    if ack['type']!='progress':break
                if ack['type']=='done':break
            ed.wait('document.querySelector("#status").textContent.startsWith("Saved to ")')
            v,a=probe(ack['path'])['streams']
            assert [v['width'],v['height'],v['color_transfer'],a['codec_name']]==[540,960,'smpte2084','aac']
            print('Brave export click -> test relay -> compiled native host -> verified HDR10 + AAC')
        finally:h.close()

def run():
    with tempfile.TemporaryDirectory(dir=SCRATCH) as scratch:
        ext=Path(scratch)/'extension';shutil.copytree(ROOT/'extension',ext)

        with browser(ext) as (br,tabs,temp):
            target=next(t for t in tabs() if t['url']=='about:blank'); page=CDP(target['webSocketDebuggerUrl'])
            item={'id':ID,'video':{'downloadAddr':ADDR},'privateItem':False,'author':{'uniqueId':'prism_fixture','privateAccount':False,'downloadSetting':0}}
            data={'__DEFAULT_SCOPE__':{'webapp.video-detail':{'itemInfo':{'itemStruct':item}}}}
            html=('<link rel="icon" href="data:,"><script type="application/json" id="__UNIVERSAL_DATA_FOR_REHYDRATION__">'+json.dumps(data)+'</script><p>Controlled test</p>').encode()
            serve(page,('Page.navigate',{'url':PAGE}),PAGE,html,'text/html')
            page.wait('document.body?.innerText==="Controlled test"'); tab=next(t for t in br.call('Target.getTargets',filter=[{'type':'tab'}])['targetInfos'] if t['url']==PAGE)
            worker=CDP(next(t['webSocketDebuggerUrl'] for t in tabs() if t['url']==BASE+'worker.mjs'))
            worker.wait('globalThis.chrome?.action?.onClicked?.hasListeners() === true')
            def trigger():
                seen=[t['id'] for t in tabs()]; br.call('Extensions.triggerAction',id=BASE.split('/')[2],targetId=tab['targetId'])
                for _ in range(60):
                    for t in tabs():
                        if t['url'].startswith(BASE+'editor.html') and t['id'] not in seen:
                            ed=CDP(t['webSocketDebuggerUrl']);ed.call('Runtime.enable');ed.wait('document.body?.dataset.ready==="true"');return ed
                    time.sleep(.1)
                raise AssertionError('No new PrismRush tab')
            ed=trigger();assert ed.eval('!document.querySelector("#load").hidden'),ed.eval('document.body.innerText')
            mp4=(ROOT/'review/Source.mp4').read_bytes()
            attach(ed,mp4)
            ed.eval('''window.realInspect=chrome.scripting.executeScript.bind(chrome.scripting);chrome.scripting.executeScript=()=>new Promise(resolve=>window.delayed=resolve);document.querySelector('#load').click();document.querySelector('#stop').click();delayed([])''')
            ed.wait('!document.querySelector("#load").disabled');assert ed.eval('nativeRequests.length===0 && !document.querySelector("video").src')
            ed.eval('chrome.scripting.executeScript=realInspect;document.querySelector("#load").click()')
            ed.wait('document.querySelector("video").readyState>=2');assert not ed.errors,ed.errors
            assert ed.eval('nativeRequests')==[{'type':'download','handle':'@prism_fixture','id':ID}]
            br.call('Browser.setDownloadBehavior',behavior='allow',downloadPath=str(temp))
            ed.eval('document.querySelector("#original").click()')
            for i in range(80):
                out=list(temp.glob('PrismRush-original-*.mp4'))
                if out and out[0].stat().st_size==len(mp4):break
                time.sleep(.1)
            assert out and out[0].read_bytes()==mp4, 'Downloaded original not identical'
            print('Brave toolbar -> fixture post -> native transport -> original matched, SHA256',hashlib.sha256(mp4).hexdigest())
            bridge(ed)
            br.call('Target.activateTarget',targetId=target['id']);stale=trigger()
            attach(stale,mp4)
            page.eval('document.querySelector("script").textContent=document.querySelector("script").textContent.replace(\'"privateItem": false\',\'"privateItem": true\')')
            stale.eval('window.requestCount=0;window.fetch=()=>{requestCount++;throw Error("Unexpected fetch")};document.querySelector("#load").click()')
            stale.wait('!document.querySelector("#load").disabled');assert stale.eval('requestCount===0 && nativeRequests.length===0'), 'Stale post fetched'
            br.call('Target.activateTarget',targetId=target['id']);blocked=trigger()
            assert blocked.eval('document.querySelector("#load").hidden && document.body.innerText.includes("No download link")')
            print('Private post blocked; no load button')
if __name__=='__main__':run()
