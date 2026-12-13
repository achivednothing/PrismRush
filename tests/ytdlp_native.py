"""Opt-in standalone host test, isolated files and no profile changes."""
from native import *
import sys,re

def run(url=None):
    with tempfile.TemporaryDirectory(dir=SCRATCH) as scratch:
        h=Host(scratch)
        try:
            if not url:
                h.send(type='download',id='6718335390845095173',handle='@demo --output foo')
                reply=h.read(); assert reply['type']=='error' and 'handle' in reply['message'].lower(),reply
                print('Unsafe handle rejected before launching yt-dlp');return
            m=re.fullmatch(r'https://www\.tiktok\.com/(@[\w.-]+)/video/([0-9]{10,22})',url,re.ASCII);assert m
            h.send(type='download',id=m[2],handle=m[1]);reply=h.read()
            assert reply.get('type')=='fetching',reply
            msg=h.read();assert msg['type']=='file',msg
            assert msg['id']==m[2] and msg['format']=='play' and 16<=msg['bytes']<=209715200
            video=bytearray()
            while len(video)<msg['bytes']:
                h.send(type='next');part=h.read();assert part['type']=='data' and part['offset']==len(video)
                b=base64.b64decode(part['data'],validate=True);assert 0<len(b)<=196608;video.extend(b)
            assert len(video)==msg['bytes'] and h.read()['type']=='complete'
            path=Path(scratch)/'sample.mp4';path.write_bytes(video);streams=probe(path)['streams'];v=next(s for s in streams if s['codec_type']=='video');assert any(s['codec_type']=='audio' for s in streams)
            print('Native play transfer',len(video),'bytes',v['width'],v['height'],v['duration'],'s')
            assert [s['codec_type'] for s in streams]==['video','audio'],'Keep one picture track and the main audio only'
            sub.check_call(['node','--input-type=module','-e',"import {checkFile} from './extension/source.mjs';import {readFileSync} from 'node:fs';await checkFile(new Blob([readFileSync(process.argv[1])]))",str(path)],cwd=ROOT)
            assert not list((Path(scratch)/'only-exports').glob('*.mp4'))
        finally:h.close()
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else None)
