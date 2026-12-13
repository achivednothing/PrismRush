"""A delayed toolbar result may not replace a more recent pasted source."""
from brave import *
with browser(ROOT/'extension') as (br,tabs,temp):
    p=CDP(next(t['webSocketDebuggerUrl'] for t in tabs() if t['url']=='about:blank'))
    p.call('Runtime.enable');p.call('Page.enable')
    p.call('Page.addScriptToEvaluateOnNewDocument',source='''chrome.scripting.executeScript=()=>new Promise(resolve=>window.completeInspection=resolve);''')
    p.call('Page.navigate',url=BASE+'editor.html#425/6718335390845095173')
    p.wait('typeof window.completeInspection==="function"')
    p.eval('document.querySelector("#tiktok").focus()');p.call('Input.insertText',text='https://www.tiktok.com/@second/video/7351234567890123456')
    p.eval('''window.completeInspection([{result:{id:'6718335390845095173',addr:'https://v16-webapp-prime.tiktok.com/example.mp4',handle:'@first'}}]);''')
    p.wait('document.body.dataset.ready==="true"');assert p.eval('document.querySelector("#load").hidden && !document.body.innerText.includes("@first") && document.querySelector("#tiktok").value.includes("@second")'),'Stale toolbar result replaced new input'
    print('Delayed toolbar result ignored after link input')
