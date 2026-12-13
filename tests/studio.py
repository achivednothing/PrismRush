"""Visual acceptance checks on a disposable Brave profile. No download or export."""
from brave import *
from PIL import Image
import colorsys,re

def excluded(rgb):
    h,s,v=colorsys.rgb_to_hsv(*(c/255 for c in rgb))
    return s>.12 and v>.05 and (72<=h*360<=169 or 250<=h*360<=329)

def check():
    ext=ROOT/'extension';manifest=json.loads((ext/'manifest.json').read_text(encoding='utf-8'))
    problems=[]
    palette=re.findall(r'#([a-f0-9]{6})\b',(ext/'studio.css').read_text(encoding='utf-8'),re.I)
    bad=sorted(set(x for x in palette if excluded(bytes.fromhex(x))))
    if bad:problems.append('Green or purple UI tokens: '+','.join(bad))
    for key,path in manifest['icons'].items():
        n=int(key);img=Image.open(ext/path).convert('RGBA');assert img.size==(n,n)
        opaque=[p[:3] for p in img.get_flattened_data() if p[3]>=220]
        if any(excluded(p) for p in opaque):problems.append('Old palette remains in '+path)
        if not any(r>220 and 75<g<185 and b<100 for r,g,b in opaque):problems.append('No studio accent on '+path)
    if not manifest['action'].get('default_icon'):problems.append('Toolbar icon not explicit')
    with browser(ext) as (br,tabs,temp):
        p=CDP(next(t['webSocketDebuggerUrl'] for t in tabs() if t['url']=='about:blank'))
        p.call('Runtime.enable');p.call('Page.enable')
        p.call('Page.navigate',url=BASE+'editor.html');p.wait('document.body?.dataset.ready==="true"')
        p.wait('document.querySelector(".brand img").naturalWidth>0')
        for w,h in [(320,720),(360,800),(390,844),(540,800),(768,1024),(840,720),(1024,768),(1366,768),(1440,900)]:
            p.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=w<650)
            time.sleep(.08)
            result=p.eval('''(()=>{const q=s=>document.querySelector(s),box=s=>q(s).getBoundingClientRect();return [document.documentElement.scrollWidth>innerWidth,box('#download').bottom>innerHeight,box('#export').bottom,box('#tiktok').width,box('#stage').height,getComputedStyle(q('#download')).backgroundColor]})()''')
            if any(result[:2]) or result[3]<165 or (w>=840 and result[2]>h):problems.append(f'{w}x{h}: layout {result}')
            if w==390:p.snap('Studio-narrow.png')
            if w==1366:p.snap('Studio-laptop.png')
            if w==1440:p.snap('Studio.png')
        p.eval('document.querySelector("#download").click()');p.wait('document.querySelector("#linkStatus").dataset.kind==="bad"')
        assert not p.errors,p.errors
    assert not problems,problems
    print('Studio palette, toolbar assets, input and export layout, invalid link, 9 viewport sizes passed')
if __name__=='__main__':check()
